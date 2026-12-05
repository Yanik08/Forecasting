# Data functions -------------------------------------------------------------
# Download and read the raw files (01), build quarterly series (02) and load
# the cleaned data used by the models (03 to 06).
#
# Notation: y = 100 * log(index), so diff(y) is quarter-on-quarter inflation
# in % and y_t - y_{t-4} is year-on-year inflation in % (log approximation).


# Small helpers ---------------------------------------------------------------

log100 <- function(x) 100 * log(x)

# Year, month and quarter of a date
year_of    <- function(date) as.numeric(format(date, "%Y"))
month_of   <- function(date) as.numeric(format(date, "%m"))
quarter_of <- function(date) (month_of(date) - 1) %/% 3 + 1

# First day of the quarter of a date (2026-08-15 -> 2026-07-01)
quarter_start <- function(date) {
  as.Date(paste(year_of(date), 3 * quarter_of(date) - 2, 1, sep = "-"))
}

# Value k periods earlier (NA for the first k values)
lag_k <- function(x, k = 1) c(rep(NA, k), x[seq_len(length(x) - k)])

# Save a table as CSV. Numbers are written with 17 digits so that they are
# read back exactly.
write_data <- function(data, file) {
  for (v in names(data)) {
    if (is.double(data[[v]]) && !inherits(data[[v]], "Date")) data[[v]] <- ifelse(is.na(data[[v]]), NA, sprintf("%.17g", data[[v]]))
  }
  write.csv(data, file, row.names = FALSE, na = "NA", quote = FALSE)
}

# Read a CSV written by write_data(); the column "date" becomes a Date
read_data <- function(file) {
  data <- read.csv(file)
  if ("date" %in% names(data)) data$date <- as.Date(data$date)
  data
}


# Raw files ------------------------------------------------------------------

# Path of a raw file, and whether it must be downloaded: only if it is not in
# data/raw/ yet, or if refresh_raw = TRUE (set in R/setup.R).
raw <- function(file) here("data", "raw", file)
needs_download <- function(file) refresh_raw || !file.exists(raw(file))

# Download `url` to `dest` exactly as the source serves it and record it in
# download_log.csv (file, source, url, date). Some servers refuse requests
# that do not look like a browser (SECO) or break over HTTP/2, so we use the
# curl package with a browser user agent and HTTP/1.1 (http_version = 2).
download_raw <- function(url, dest, source) {
  message("Downloading: ", basename(dest))
  handle <- curl::new_handle(useragent = "Mozilla/5.0", http_version = 2, failonerror = TRUE)
  result <- try(curl::curl_download(url, dest, handle = handle, quiet = TRUE), silent = TRUE)
  if (inherits(result, "try-error")) {
    unlink(dest)                                  # never keep a broken file
    stop("Download failed for ", basename(dest), " from ", url)
  }

  # Log: replace the line of this file, or add it
  log_file <- file.path(dirname(dest), "download_log.csv")
  entry <- data.frame(file = basename(dest), source = source, url = url,
                      downloaded = format(Sys.time(), "%Y-%m-%d %H:%M"))
  if (file.exists(log_file)) {
    log <- read.csv(log_file)
    entry <- rbind(log[log$file != basename(dest), ], entry)
  }
  write.csv(entry[order(entry$file), ], log_file, row.names = FALSE)
}

# BFS: download link of the latest release of a table, from its BFS number
# (e.g. "su-d-05.02.66"). Every release gets a new asset id (damId); the
# newest release has the largest id. The jsonlite package reads the answer.
bfs_latest <- function(bfs_number) {
  api <- paste0("https://dam-api.bfs.admin.ch/hub/api/dam/assets?orderNr=", bfs_number)
  res <- jsonlite::fromJSON(api, simplifyVector = FALSE)
  if (length(res$data) == 0) stop("No BFS asset found for ", bfs_number)

  ids <- numeric(length(res$data))
  for (i in seq_along(res$data)) ids[i] <- res$data[[i]]$ids$damId
  newest <- res$data[[which.max(ids)]]

  for (link in newest$links) {
    if (link$rel == "master") return(link$href)
  }
}

# SNB data portal: CSV link for a data cube. dim_sel picks series,
# e.g. "D0(M0),D1(EUR1,USD1)"; NULL takes every series in the cube.
# Always give `from`: without it some cubes return only the last 13 months.
snb_url <- function(cube, from, dim_sel = NULL) {
  url <- paste0("https://data.snb.ch/api/cube/", cube, "/data/csv/en?fromDate=", from)
  if (!is.null(dim_sel)) url <- paste0(url, "&dimSel=", dim_sel)
  url
}

# Eurostat API: CSV link for a dataset. key picks the series, one value per
# dimension separated by "." and alternatives by "+", e.g. "M.I25.TOTAL.EA"
# = monthly, index 2025 = 100, all items, euro area.
eurostat_url <- function(dataset, key) {
  paste0("https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/", dataset, "/",
         key, "?format=SDMX-CSV&compressed=false")
}


# Reading the raw files ------------------------------------------------------

# SNB CSV files: 2 metadata lines and a blank line, then ";"-separated values
read_snb <- function(path) read.csv(path, sep = ";", skip = 2)

# Monthly dates written "2026-11" -> 2026-11-01
month_date <- function(x) as.Date(paste0(x, "-01"))

# Excel stores dates as days since 1899-12-30 ("30286" = 1982-12-01)
excel_date <- function(x) as.Date(as.numeric(x), origin = "1899-12-30")

# SECO quarterly GDP workbook: one sheet per concept (nom_q, real_q, defl_q).
# The first row read holds the ESA codes (B1GQ = GDP, ...) above the level
# columns; each level column is followed by its growth rate (no code), which
# we drop. Returns one row per quarter and code.
read_seco_q <- function(path, sheet) {
  x <- as.data.frame(readxl::read_excel(path, sheet = sheet, skip = 10, col_names = FALSE,
                                        .name_repair = "minimal"))
  codes <- as.character(unlist(x[1, ]))   # unlist: the columns have different types
  body  <- x[-1, ]
  body  <- body[grepl("^[0-9]{4}$", body[, 1]), ]          # data rows only

  out <- NULL
  for (j in 3:ncol(x)) {
    if (is.na(codes[j])) next                              # growth-rate column
    year    <- as.numeric(body[, 1])
    quarter <- as.numeric(body[, 2])
    out <- rbind(out, data.frame(date    = as.Date(paste(year, 3 * quarter - 2, 1, sep = "-")),
                                 concept = sheet,
                                 year    = year,
                                 quarter = quarter,
                                 code    = codes[j],
                                 value   = as.numeric(body[, j])))
  }
  out
}

# BFS CPI weights workbook: one sheet per basket (LIK1914, ..., LIK2025),
# with the column headers in row 4.
# - until LIK1993: one weight per basket ("Weight" or "Gewichte / Poids");
# - from LIK2000: one column per year ("2000/01", "2002", ...); "2000/01"
#   covers 2000 and 2001.
# Only LIK2015 and later have the Code column. The German item name sits in
# a different column depending on its level, so we take the first non-empty
# one. Returns one row per item and year.
read_cpi_weights <- function(path, sheet) {
  x <- as.data.frame(readxl::read_excel(path, sheet = sheet, col_names = FALSE,
                                        col_types = "text", na = c("", "…"),
                                        .name_repair = "minimal"))
  header <- as.character(unlist(x[4, ]))
  body   <- x[-(1:4), ]
  basket <- as.numeric(substr(gsub("[^0-9]", "", sheet), 1, 4))   # "LIK1993" -> 1993

  # Position of the first column whose header is one of `names`
  column <- function(names) which(header %in% names)[1]
  col_code  <- column("Code")
  col_level <- column(c("PosLevel", "Level"))
  name_de   <- column(c("PosNameDE", "PosName_DE", "PosTxt_D"))
  name_fr   <- column(c("PosNameFR", "PosName_FR", "Position_F"))

  # Item name: first non-empty cell between the German name and the French name
  item <- character(nrow(body))
  for (i in 1:nrow(body)) {
    names_i <- as.character(unlist(body[i, name_de:(name_fr - 1)]))
    item[i] <- names_i[!is.na(names_i)][1]
  }

  items <- data.frame(
    basket = basket,
    code   = if (is.na(col_code)) NA else body[, col_code],
    pos_no = suppressWarnings(as.numeric(body[, column("PosNo")])),
    level  = if (is.na(col_level)) NA else as.numeric(body[, col_level]),
    item   = item)

  # One block of rows per weight column and year
  out <- NULL
  for (j in seq_along(header)) {
    h <- header[j]
    if (is.na(h)) next
    if (grepl("^(19|20)[0-9]{2}", h))               years <- as.numeric(substr(h, 1, 4))
    else if (h %in% c("Weight", "Gewichte / Poids")) years <- basket
    else next                                        # not a weight column
    if (h == "2000/01") years <- 2000:2001
    for (year in years) {
      out <- rbind(out, data.frame(items[, 1, drop = FALSE], year = year, items[, -1],
                                   weight = suppressWarnings(as.numeric(body[, j]))))  # text -> NA
    }
  }

  out <- out[!is.na(out$pos_no) & !is.na(out$weight), ]   # drop footnotes and empty years
  out <- unique(out)                  # Total and main groups are repeated above
                                      # the special aggregates
  rownames(out) <- NULL
  out
}

# Rates are mostly text like "1,25 %", but when the table was copied Excel
# turned whole numbers like "2 %" into the number 0.02. Both become 1.25, 2, ...
percent <- function(x) {
  out <- rep(NA, length(x))
  for (i in seq_along(x)) {
    if (grepl("%", x[i])) {
      number <- gsub("[^0-9,.-]", "", x[i])          # keep digits, comma, point
      out[i] <- as.numeric(gsub(",", ".", number))    # "1,25" -> 1.25
    } else {
      out[i] <- as.numeric(x[i]) * 100                # 0.02 -> 2
    }
  }
  out
}


# Cleaning -------------------------------------------------------------------

# From one row per date and series (long) to one column per series (wide)
to_wide <- function(date, series, value) {
  dates <- sort(unique(date))
  out <- data.frame(date = dates)
  for (s in unique(series)) {
    rows <- series == s
    out[[s]] <- value[rows][match(dates, date[rows])]
  }
  out
}

# Checks of a cleaned series: period, missing values, duplicated dates and
# missing periods (by = "month" or "quarter")
check_series <- function(data, by = "month") {
  data.frame(from       = min(data$date),
             to         = max(data$date),
             na         = sum(is.na(data[, names(data) != "date"])),
             duplicates = sum(duplicated(data$date)),
             missing    = length(seq(min(data$date), max(data$date), by = by)) - nrow(data))
}

# Quarterly averages of a monthly series (complete quarters only).
# `date` and `value` are vectors; returns a data frame (date, value).
to_quarterly <- function(date, value) {
  quarters <- unique(quarter_start(date))
  out <- data.frame(date = quarters, value = NA)
  for (i in seq_along(quarters)) {
    in_quarter <- quarter_start(date) == quarters[i]
    if (sum(in_quarter) == 3) out$value[i] <- mean(value[in_quarter])
  }
  out[!is.na(out$value), ]
}


# Data for the models --------------------------------------------------------

# Quarterly data from `start`, with the block weights (in % of the basket),
# the external drivers with their lagged levels, and the log variables.
load_quarterly <- function(start) {
  data    <- read_data(file.path(processed_dir, "quarterly_data.csv"))
  weights <- read_data(file.path(processed_dir, "cpi_weights_full.csv"))
  drivers <- read_data(file.path(processed_dir, "drivers.csv"))

  # Lagged levels x_l1, ..., x_l4 of each driver, computed on the full driver
  # series so that the first quarters of the sample have their lags
  drivers <- drivers[order(drivers$date), ]
  for (v in c("mortgage_rate", "hicp_ea", "ea_goods_chf")) {
    for (k in 1:4) drivers[[paste0(v, "_l", k)]] <- lag_k(drivers[[v]], k)
  }

  # Weights by year, drivers by date
  data$year <- year_of(data$date)
  data <- merge(data, weights[, c("year", "w_rent", "w_oil", "w_domestic", "w_imported")],
                by = "year", all.x = TRUE)
  data <- merge(data, drivers, by = "date", all.x = TRUE)
  data <- data[data$date >= start, ]
  data <- data[order(data$date), ]
  rownames(data) <- NULL

  # Block weights: all oil is imported, all rents are domestic
  data$w_imp_xoil  <- data$w_imported - data$w_oil
  data$w_dom_xrent <- data$w_domestic - data$w_rent

  # Logs x 100
  data$y_cpi       <- log100(data$cpi_total)
  data$y_oil       <- log100(data$cpi_oil)
  data$y_rent      <- log100(data$cpi_rent)
  data$y_imp_xoil  <- log100(data$cpi_imp_xoil)
  data$y_dom_xrent <- log100(data$cpi_dom_xrent)
  data$y_brent     <- log100(data$brent_usd)            # Brent, USD per barrel
  data$y_usd       <- log100(data$chf_per_usd)          # CHF per USD
  data$pi_cpi      <- data$y_cpi - lag_k(data$y_cpi, 4) # headline y-y inflation, %
  data
}

# Block weights of the last observed year, as a named vector
latest_weights <- function(hist) {
  last <- hist[nrow(hist), ]
  c(oil = last$w_oil, rent = last$w_rent, imp_xoil = last$w_imp_xoil, dom_xrent = last$w_dom_xrent)
}
