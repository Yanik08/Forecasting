# 01_load_data.R -----------------------------------------------------------
# Downloads every raw data file into data/raw/ and reads it into R.
#
# - A file is downloaded only if it is not in data/raw/ yet, so a normal run
#   uses the committed snapshots and reproduces our results exactly.
# - Set refresh_raw <- TRUE (in R/setup.R) to replace all snapshots with the
#   latest releases; download_log.csv records when each file was fetched.
# - Raw files are never edited. All cleaning happens in 02_dta_cleaning.qmd.
# Download and reading helpers (raw(), download_raw(), read_snb(), ...) are
# in R/functions_data.R.

# Packages, functions and settings (refresh_raw)
source(here::here("R", "setup.R"))

dir.create(here("data", "raw"), recursive = TRUE, showWarnings = FALSE)


# 1. Swiss CPI, detailed indices ------------------------------------------
# BFS, LIK (Dec 2025 = 100), detailed results since 1982, basket structure
# 2025, incl. special aggregates [LIK25B25], BFS number su-d-05.02.66.
# Monthly, not seasonally adjusted. Includes the aggregates we need for the
# blocks: petroleum products (112_101), housing rental (113_101), domestic
# (1819_118) and imported products (1819_119).
# The file only holds the weights of the current year, so the weights of
# every year are read in part 2.
f_cpi <- "bfs_cpi_LIK25B25.xlsx"
if (needs_download(f_cpi)) {
  download_raw(bfs_latest("su-d-05.02.66"), raw(f_cpi), "BFS su-d-05.02.66")
}

x <- as.data.frame(readxl::read_excel(raw(f_cpi), sheet = "INDEX_m", skip = 3,
                                      na = c("", "...")))   # "..." = not available yet
x <- x[!is.na(x$PosNo), ]                # drop footnotes under the table
x <- x[!duplicated(x$Code), ]            # Total and main groups are repeated
                                         # above the special aggregates

# One row per item and month. Monthly columns are named by their Excel date
# number ("30286" = 1982-12-01).
months <- grep("^[0-9]{5}$", names(x), value = TRUE)
pieces <- list()
for (m in months) {
  pieces[[m]] <- data.frame(code   = x[, 1],
                            pos_no = x[, 2],
                            level  = x[, 4],
                            coicop = sub("^'", "", x[, 5]),
                            item   = x[, 13],
                            date   = excel_date(m),
                            index  = as.numeric(x[[m]]))
}
cpi_index <- do.call(rbind, pieces)
rownames(cpi_index) <- NULL


# 2. Swiss CPI, weights of every basket since 1914 -------------------------
# BFS, LIK detailed weights of the original baskets [GEWICHTUNGEN],
# BFS number su-d-05.02.90. One sheet per basket (see read_cpi_weights()).
# Weights in % of the total. Until 1993 one weight per basket, valid until
# the next basket; since 2000 one weight per year. Codes (e.g. "1819_119")
# exist only from basket 2015; older baskets are identified by pos_no.
# The sheet LIK20->LIK25 maps the 2020 basket to the 2025 one and holds no
# new weights, so it is skipped.
f_cpi_w <- "bfs_cpi_weights.xlsx"
if (needs_download(f_cpi_w)) {
  download_raw(bfs_latest("su-d-05.02.90"), raw(f_cpi_w), "BFS su-d-05.02.90")
}

cpi_weights <- NULL
for (sheet in readxl::excel_sheets(raw(f_cpi_w))) {
  if (sheet == "LIK20->LIK25") next
  cpi_weights <- rbind(cpi_weights, read_cpi_weights(raw(f_cpi_w), sheet))
}


# 3. Swiss GDP, quarterly -------------------------------------------------
# SECO, quarterly national accounts, production approach, seasonally,
# calendar and sport-event adjusted (qna_p_cssa). CHF million; real = chained
# volumes, reference year 2020. If the link breaks after a SECO update, take
# the new one from https://www.seco.admin.ch/en/gross-domestic-product
f_gdp <- "seco_qna_p_cssa.xlsx"
if (needs_download(f_gdp)) {
  download_raw("https://www.seco.admin.ch/dam/en/sd-web/ov1gH4D7B7tT/qna_p_cssa.xlsx",
               raw(f_gdp), "SECO qna_p_cssa")
}

gdp <- NULL
for (sheet in c("nom_q", "real_q", "defl_q")) gdp <- rbind(gdp, read_seco_q(raw(f_gdp), sheet))


# 4. Exchange rates CHF per EUR and per USD --------------------------------
# SNB data portal, cube devkum, monthly averages (M0), CHF per 1 EUR / 1 USD.
f_fx <- "snb_fx_devkum.csv"
if (needs_download(f_fx)) {
  download_raw(snb_url("devkum", from = "1987-08", dim_sel = "D0(M0),D1(EUR1,USD1)"),
               raw(f_fx), "SNB devkum")
}

x  <- read_snb(raw(f_fx))
fx <- data.frame(date         = month_date(x$Date),
                 currency     = sub("1$", "", x$D1),     # "EUR1" -> "EUR"
                 chf_per_unit = x$Value)


# 5. Official policy rates ------------------------------------------------
# SNB data portal, cube snboffzisa, end of month, in %, since 2000.
# LZ = SNB policy rate (only since June 2019); UG0 / OG0 = lower / upper bound
# of the SNB's target range for the 3-month CHF Libor (Jan 2000 - June 2019).
# Also contains Fed (UG1, OG1), ECB (H, SRF, EF), BoE (L0) and BoJ (L1) rates.
f_policy <- "snb_policy_rates_snboffzisa.csv"
if (needs_download(f_policy)) {
  download_raw(snb_url("snboffzisa", from = "2000-01",
                       dim_sel = "D0(LZ,UG0,OG0,UG1,OG1,H,SRF,EF,L0,L1)"),
               raw(f_policy), "SNB snboffzisa")
}

x <- read_snb(raw(f_policy))
policy_rates <- data.frame(date = month_date(x$Date), series = x$D0, rate = x$Value)


# 6. Brent crude oil price ------------------------------------------------
# U.S. Energy Information Administration (EIA), Europe Brent spot price FOB,
# USD per barrel, monthly average (series RBRTE, the source of FRED's
# MCOILBRENTEU). Sheet "Data 1": 2 title rows, then the date (15th of each
# month) and the price.
f_brent <- "eia_brent_RBRTEm.xls"
if (needs_download(f_brent)) {
  download_raw("https://www.eia.gov/dnav/pet/hist_xls/RBRTEm.xls", raw(f_brent), "EIA RBRTE")
}

x <- as.data.frame(readxl::read_excel(raw(f_brent), sheet = "Data 1", skip = 2))
brent <- data.frame(date      = as.Date(format(as.Date(x[, 1]), "%Y-%m-01")),  # 15th -> 1st
                    brent_usd = x[, 2])


# 7. Euro area HICP -------------------------------------------------------
# Eurostat, prc_hicp_minr (HICP, ECOICOP ver. 2), euro area (EA, changing
# composition), index 2025 = 100, not seasonally adjusted.
# TOTAL = all items, TOT_X_NRG = all items excluding energy.
# CSV from the Eurostat API: one row per month and series,
# TIME_PERIOD = "2026-11", OBS_VALUE = index.
f_hicp <- "eurostat_hicp_ea.csv"
if (needs_download(f_hicp)) {
  download_raw(eurostat_url("prc_hicp_minr", "M.I25.TOTAL+TOT_X_NRG.EA"), raw(f_hicp),
               "Eurostat prc_hicp_minr")
}

x <- read.csv(raw(f_hicp))
hicp_ea <- data.frame(date = month_date(x$TIME_PERIOD), coicop18 = x$coicop18, index = x$OBS_VALUE)


# 8. Registered unemployed by canton --------------------------------------
# BFS (source: SECO), monthly since 1973, BFS number ts-x-03.03.02.04.
# Note: the switch to the LAMDA system creates a break in Dec 2025 / Jan 2026.
f_unemp <- "bfs_unemployed_by_canton.csv"
if (needs_download(f_unemp)) {
  download_raw(bfs_latest("ts-x-03.03.02.04"), raw(f_unemp), "BFS ts-x-03.03.02.04")
}

x <- read.csv(raw(f_unemp), colClasses = "character", fileEncoding = "UTF-8-BOM")
unemployed <- data.frame(date       = month_date(x$PERIOD),
                         region     = x$REGION,
                         canton     = x$CANTON,
                         unemployed = as.numeric(x$VALUE),
                         status     = x$STATUS)


# 9. Mortgage reference rate for rents ------------------------------------
# Federal Office for Housing (BWO/OFL), reference rate and average mortgage
# rate, published quarterly. No API: the table was copied by hand from
# https://www.bwo.admin.ch/de/entwicklung-referenzzinssatz-und-durchschnittszinssatz
# and is the only file in data/raw/ that is not downloaded by this script.
f_bwo <- "bwo_reference_rate.xlsx"
if (!file.exists(raw(f_bwo))) {
  stop(f_bwo, " is missing: it has no API and must be in data/raw/ (see README).")
}

# Since Dec 2011 the reference rate is the average rate rounded to the
# nearest 0.25 pp (footnote in the source table).
x <- as.data.frame(readxl::read_excel(raw(f_bwo), col_types = "text"))
x <- x[!is.na(x[, 2]), ]                         # drop the footnote row
reference_rate <- data.frame(valid_from        = excel_date(x[, 2]),
                             reference_rate    = percent(x[, 1]),
                             avg_mortgage_rate = percent(x[, 3]),
                             survey_date       = excel_date(x[, 4]))
reference_rate <- reference_rate[order(reference_rate$valid_from), ]


# 10. Variable mortgage rate ------------------------------------------------
# SNB data portal, cube zikrepro (interest rates for new business), variable
# mortgages (MV), mean over banks (M), monthly, in %, since 1980.
# Before September 2008, rent adjustments were legally tied to the variable
# mortgage rate of the leading local bank; the reference rate (section 9)
# replaced it. We use this series to extend the reference rate before 2008.
f_mortgage <- "snb_variable_mortgage_zikrepro.csv"
if (needs_download(f_mortgage)) {
  download_raw(snb_url("zikrepro", from = "1980-01", dim_sel = "D0(M),D1(MV)"),
               raw(f_mortgage), "SNB zikrepro")
}

x <- read_snb(raw(f_mortgage))
variable_mortgage <- data.frame(date = month_date(x$Date), variable_mortgage_rate = x$Value)


# 11. Euro area HICP for goods ---------------------------------------------
# Eurostat, prc_hicp_minr, euro area, goods (GD = food, energy and industrial
# goods), index 2025 = 100, not seasonally adjusted, monthly since 2000.
# Driver of imported goods excl. oil, converted into CHF in 02.
f_hicp_goods <- "eurostat_hicp_ea_goods.csv"
if (needs_download(f_hicp_goods)) {
  download_raw(eurostat_url("prc_hicp_minr", "M.I25.GD.EA"), raw(f_hicp_goods),
               "Eurostat prc_hicp_minr")
}

x <- read.csv(raw(f_hicp_goods))
hicp_ea_goods <- data.frame(date = month_date(x$TIME_PERIOD), index = x$OBS_VALUE)
hicp_ea_goods <- hicp_ea_goods[!is.na(hicp_ea_goods$index), ]   # the index starts in 2000


message("01_load_data.R done: cpi_index, cpi_weights, gdp, fx, policy_rates, brent, ",
        "hicp_ea, unemployed, reference_rate, variable_mortgage, hicp_ea_goods")
