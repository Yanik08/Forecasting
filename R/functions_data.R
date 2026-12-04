# Data functions -------------------------------------------------------------
# Download and read the raw files (scripts/01_load_data.R), build quarterly
# series (scripts/02_dta_cleaning.R) and load the cleaned data used by the
# models (scripts/03 to 06).
#
# Notation: y = 100 * log(index), so diff(y) is quarter-on-quarter inflation
# in % and y_t - y_{t-4} is year-on-year inflation in % (log approximation).


# Raw files ------------------------------------------------------------------

# Path of a raw file, and whether it must be downloaded: only if it is not in
# data/raw/ yet, or if refresh_raw = TRUE (set in R/setup.R).
raw <- function(file) here("data", "raw", file)
needs_download <- function(file) refresh_raw || !file.exists(raw(file))

# Download `url` to `dest` exactly as the source serves it (raw, untouched)
# and record it in download_log.csv next to the file (file, source, url,
# date), so we always know which vintage of the data we used.
download_raw <- function(url, dest, source) {
  message("Downloading: ", basename(dest))
  # Some servers refuse requests that don't look like a browser (SECO) or
  # break over HTTP/2, so we send a browser user agent and use HTTP/1.1
  # (http_version = 2 is curl's code for HTTP/1.1).
  handle <- curl::new_handle(useragent = "Mozilla/5.0", http_version = 2,
                             failonerror = TRUE)
  ok <- tryCatch({
    curl::curl_download(url, dest, handle = handle, quiet = TRUE)
    TRUE
  }, error = function(e) { message(conditionMessage(e)); FALSE })
  if (!ok) {
    unlink(dest)                                  # never keep a broken file
    stop("Download failed for ", basename(dest), " from ", url)
  }
  log_download(dest, source, url)
}

# Add (or replace) the line for `dest` in download_log.csv.
log_download <- function(dest, source, url) {
  log_file <- file.path(dirname(dest), "download_log.csv")
  entry <- data.frame(file = basename(dest), source = source, url = url,
                      downloaded = format(Sys.time(), "%Y-%m-%d %H:%M"))
  if (file.exists(log_file)) {
    log <- utils::read.csv(log_file, stringsAsFactors = FALSE)
    entry <- rbind(log[log$file != entry$file, ], entry)
  }
  utils::write.csv(entry[order(entry$file), ], log_file, row.names = FALSE)
  invisible(dest)
}

# BFS (Federal Statistical Office): download link of the latest release of a
# table, found through the DAM API from its BFS number (e.g. "su-d-05.02.66").
# Every release gets a new asset id, but the BFS number stays the same.
bfs_latest <- function(bfs_number) {
  api <- paste0("https://dam-api.bfs.admin.ch/hub/api/dam/assets?orderNr=", bfs_number)
  res <- jsonlite::fromJSON(api, simplifyVector = FALSE)
  if (length(res$data) == 0) stop("No BFS asset found for ", bfs_number)
  ids   <- vapply(res$data, function(a) a$ids$damId, numeric(1))
  asset <- res$data[[which.max(ids)]]                       # newest release
  Filter(function(l) l$rel == "master", asset$links)[[1]]$href
}

# SNB data portal: CSV link for a data cube. dim_sel picks series,
# e.g. "D0(M0),D1(EUR1,USD1)"; NULL takes every series in the cube.
# Always give `from`: without it some cubes return only the last 13 months.
snb_url <- function(cube, from, dim_sel = NULL) {
  url <- paste0("https://data.snb.ch/api/cube/", cube, "/data/csv/en?fromDate=", from)
  if (!is.null(dim_sel)) url <- paste0(url, "&dimSel=", dim_sel)
  url
}

# Eurostat API: CSV link (SDMX-CSV) for a dataset. key picks the series,
# one value per dimension separated by "." and alternatives by "+", e.g.
# "M.I25.TOTAL.EA" = monthly, index 2025 = 100, all items, euro area.
eurostat_url <- function(dataset, key) {
  paste0("https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/", dataset, "/",
         key, "?format=SDMX-CSV&compressed=false")
}

# SNB CSV files start with 2 metadata lines (cube id, publishing date) and a
# blank line; values are ";" separated.
read_snb <- function(path) {
  readr::read_delim(path, delim = ";", skip = 2, show_col_types = FALSE)
}

# Excel stores dates as days since 1899-12-30; readxl turns date column
# headers into these numbers ("30286" = 1982-12-01).
excel_date <- function(x) as.Date(as.numeric(x), origin = "1899-12-30")

# SECO quarterly GDP workbook: one sheet per concept (nom_q, real_q, defl_q).
# Row 11 holds the ESA codes (B1GQ = GDP, ...) above the level columns; each
# level column is followed by its q-o-q growth rate, which we drop.
read_seco_q <- function(path, sheet) {
  x <- readxl::read_excel(path, sheet = sheet, skip = 10, col_names = FALSE,
                          .name_repair = "minimal")
  codes <- as.character(unlist(x[1, ]))
  level_cols <- which(!is.na(codes) & seq_along(codes) > 2)
  body <- x[-1, ]
  body <- body[grepl("^[0-9]{4}$", body[[1]]), ]           # data rows only
  values <- lapply(level_cols, function(j) as.numeric(body[[j]]))
  names(values) <- codes[level_cols]
  tibble::tibble(year = as.integer(body[[1]]), quarter = as.integer(body[[2]])) |>
    dplyr::bind_cols(tibble::as_tibble(values)) |>
    tidyr::pivot_longer(-c(year, quarter), names_to = "code", values_to = "value") |>
    dplyr::mutate(date = lubridate::make_date(year, 3 * quarter - 2, 1),
                  concept = sheet, .before = 1)
}

# BFS CPI weights workbook: one sheet per basket (LIK1914, ..., LIK2025), all
# with column headers in row 4 but different layouts:
# - until LIK1993 one weight per basket ("Weight" or "Gewichte / Poids"),
#   valid from the basket year until the next basket;
# - from LIK2000 one column per year ("2000/01", "2002", ...), because the
#   BFS updates the weights every year. "2000/01" covers 2000 and 2001;
#   empty future columns (2027-2030) are dropped.
# Only LIK2015 and later have the Code column (e.g. "1819_119") used in the
# index file; older baskets are identified by PosNo only. The German item
# name sits in a different column depending on its level, so we take the
# first non-empty one.
read_cpi_weights <- function(path, sheet) {
  x <- readxl::read_excel(path, sheet = sheet, col_names = FALSE, col_types = "text",
                          na = c("", "…"),      # "…" = not available
                          .name_repair = "minimal")
  hdr  <- as.character(unlist(x[4, ]))
  body <- x[-(1:4), ]
  col  <- function(names) which(hdr %in% names)[1]

  name_de <- col(c("PosNameDE", "PosName_DE", "PosTxt_D"))
  name_fr <- col(c("PosNameFR", "PosName_FR", "Position_F"))
  w_cols  <- which(grepl("^(19|20)[0-9]{2}", hdr) | hdr %in% c("Weight", "Gewichte / Poids"))
  basket  <- as.integer(stringr::str_extract(sheet, "[0-9]{4}"))

  items <- tibble::tibble(
    basket = basket,
    code   = if (is.na(col("Code"))) NA_character_ else body[[col("Code")]],
    pos_no = suppressWarnings(as.numeric(body[[col("PosNo")]])),
    level  = if (is.na(col(c("PosLevel", "Level")))) NA_real_
             else as.numeric(body[[col(c("PosLevel", "Level"))]]),
    item   = apply(body[, name_de:(name_fr - 1)], 1, function(v) v[!is.na(v)][1]))

  weights <- lapply(w_cols, function(j) {
    years <- if (grepl("^(19|20)[0-9]{2}", hdr[j])) as.integer(substr(hdr[j], 1, 4)) else basket
    if (hdr[j] == "2000/01") years <- 2000:2001
    tidyr::expand_grid(dplyr::mutate(items, weight = as.numeric(body[[j]])), year = years)
  })
  dplyr::bind_rows(weights) |>
    dplyr::filter(!is.na(pos_no), !is.na(weight)) |>     # drop footnotes and empty years
    dplyr::distinct() |>                       # Total and main groups are repeated
                                               # above the special aggregates
    dplyr::relocate(year, .after = basket)
}

# Rates are mostly text like "1,25 %", but when the table was copied Excel
# turned whole numbers like "2 %" into the number 0.02. Both become 1.25, 2, ...
percent <- function(x) {
  out <- parse_number(x, locale = locale(decimal_mark = ","))
  plain <- !str_detect(x, "%")
  out[plain] <- as.numeric(x[plain]) * 100
  out
}


# Cleaning -------------------------------------------------------------------

# Quarterly averages of a monthly series (complete quarters only)
to_quarterly <- function(data, col) {
  data %>%
    group_by(date = floor_date(date, "quarter")) %>%
    summarise(value = mean(.data[[col]]), n_months = n(), .groups = "drop") %>%
    filter(n_months == 3) %>%
    select(date, value)
}


# Data for the models --------------------------------------------------------

log100 <- function(x) 100 * log(x)

# Quarterly data from `start`, with the block weights (in % of the basket),
# the external drivers and the log variables used by the models.
load_quarterly <- function(start) {
  # Weights: one row per year (published from 2016, recovered before), joined
  # by year. We take them from cpi_weights_full.csv rather than from
  # quarterly_data.csv, because the cleaning notebook writes
  # quarterly_data.csv without weight columns.
  weights <- read_csv(here("data", "processed", "cpi_weights_full.csv"), show_col_types = FALSE)
  weights <- select(weights, year, w_rent, w_oil, w_domestic, w_imported)

  # External drivers of the ARIMA blocks (built in 02_dta_cleaning.R), with
  # their lagged levels x_l1, ..., x_l4. The lags are computed on the full
  # driver series before the sample is cut, so that the first quarters of the
  # sample have their lags.
  drivers <- read_csv(here("data", "processed", "drivers.csv"), show_col_types = FALSE)
  drivers <- arrange(drivers, date)
  for (v in c("mortgage_rate", "hicp_ea", "ea_goods_chf")) {
    for (k in 1:4) {
      drivers[[paste0(v, "_l", k)]] <- lag(drivers[[v]], k)
    }
  }

  data <- read_csv(here("data", "processed", "quarterly_data.csv"), show_col_types = FALSE)
  data %>%
    select(-starts_with("w_")) %>%
    mutate(year = year(date)) %>%
    left_join(weights, by = "year") %>%
    left_join(drivers, by = "date") %>%
    filter(date >= start) %>%
    arrange(date) %>%
    # Block weights: imported excl. oil = imported - oil, domestic excl.
    # rents = domestic - rents (all oil is imported, all rents are domestic)
    mutate(w_imp_xoil  = w_imported - w_oil,
           w_dom_xrent = w_domestic - w_rent,
           y_cpi       = log100(cpi_total),
           y_oil       = log100(cpi_oil),
           y_rent      = log100(cpi_rent),
           y_imp_xoil  = log100(cpi_imp_xoil),
           y_dom_xrent = log100(cpi_dom_xrent),
           y_brent     = log100(brent_usd),       # Brent, USD per barrel
           y_usd       = log100(chf_per_usd),     # CHF per USD
           pi_cpi      = y_cpi - lag(y_cpi, 4))   # headline y-y inflation, %
}

# Block weights of the last observed year, as a named vector
latest_weights <- function(hist) {
  last <- hist[nrow(hist), ]
  c(oil = last$w_oil, rent = last$w_rent,
    imp_xoil = last$w_imp_xoil, dom_xrent = last$w_dom_xrent)
}
