# setup.R --------------------------------------------------------------------
# Packages, functions and settings of the project, in one place. Every script
# (01-06) starts with source(here::here("R", "setup.R")), so each one
# can be run on its own; main.R runs them all in order.
# Change the settings here and nowhere else.


# Packages -------------------------------------------------------------------
# Base R does the computations. Packages are used only where writing the
# code ourselves would be long and is not what the course is about:
#   here      paths relative to the project folder
#   readxl    Excel raw files (01)
#   curl      downloads (01), jsonlite: BFS download API (01)
#   seasonal  X-13ARIMA-SEATS
#   urca      unit-root tests (ADF, KPSS) and their critical values (03)
#   ggplot2   the figures of the report (05, 06)
#   knitr     main.R extracts the R code of the notebooks
packages <- c("here", "readxl", "curl", "jsonlite", "seasonal", "urca", "ggplot2", "knitr")
for (p in packages) {
  if (!requireNamespace(p, quietly = TRUE)) stop("Please install the package ", p)
}
library(here)
library(ggplot2)
here::i_am("R/setup.R")


# Functions ------------------------------------------------------------------
source(here("R", "functions_data.R"))        # download, reading, load_quarterly()
source(here("R", "functions_seasonal.R"))    # seasonality test, X-13
source(here("R", "functions_models.R"))      # model selection, ARIMA, oil ECM
source(here("R", "functions_forecast.R"))    # point forecasts, aggregation
source(here("R", "functions_evaluation.R"))  # Ljung-Box, Jarque-Bera, Newey-West, DM


# Folders ----------------------------------------------------------------------
processed_dir <- here("data", "processed")  # cleaned data (02), used by 03-06
output_dir    <- here("output")           # tables of results (04-06)
figures_dir   <- here("figures")          # charts (05, 06)
for (d in c(processed_dir, output_dir, figures_dir)) dir.create(d, recursive = TRUE, showWarnings = FALSE)


# Settings -------------------------------------------------------------------

# Data: TRUE downloads the latest release of every series into data/raw/
# when 01 runs (FALSE uses the files already there)
refresh_raw <- FALSE

# The four blocks, always in this order
block_names <- c("oil", "rent", "imp_xoil", "dom_xrent")

# Samples and horizon
start_estimation <- as.Date("2000-01-01")  # first quarter used by the models
first_origin     <- as.Date("2012-10-01")  # first origin of the evaluation (2012Q4)
fcst_horizon     <- 12                     # quarters: 2026Q4-2029Q3

# Model of each block --------------------------------------------------------
# ARIMA(p,1,q) with drift, on 100 * log(index) seasonally adjusted with X-13.
# Orders and drivers selected by BIC in 03, section 5.
#
# dummies: each is c(from, to). It shifts quarterly growth during that
#   period only and is zero in the forecast (see fit_arima()).
#   - strong_franc: the strong-franc period 2009Q1-2016Q4 (imported goods);
#   - outlier_...:  one quarter (from = to) where X-13 detects a level shift.
#
# driver: an external variable (drivers.csv, built in 02), lagged:
#   driver_lags = L: its changes lagged 1 to L quarters, one coefficient each;
#   driver_sum  = K: its change over the previous K quarters, one coefficient.
#   driver_path: its path in the forecast. "level" (default) = held at its
#   last value; "mean" = grows at its average quarterly change since 2000.
arima_specs <- list(
  rent      = list(order   = c(3, 1, 0),
                   dummies = list(outlier_2000q4 = c(from = "2000-10-01", to = "2000-10-01")),
                   driver  = "mortgage_rate", driver_lags = 2),
  imp_xoil  = list(order   = c(2, 1, 0),
                   dummies = list(strong_franc   = c(from = "2009-01-01", to = "2016-10-01"),
                                  outlier_2011q4 = c(from = "2011-10-01", to = "2011-10-01")),
                   driver  = "ea_goods_chf", driver_lags = 1, driver_path = "mean"),
  dom_xrent = list(order   = c(1, 1, 0),
                   dummies = list(outlier_2023q1 = c(from = "2023-01-01", to = "2023-01-01")),
                   driver  = "hicp_ea", driver_sum = 4, driver_path = "mean"),
  # Benchmarks for the evaluation (05), on headline CPI adjusted with X-13:
  headline     = list(order = c(0, 1, 1)),   # ARIMA with the lowest BIC on headline CPI
  headline_ar1 = list(order = c(1, 1, 0))    # AR(1) on quarterly headline inflation
)

# Oil scenario (06)
oil_shock_date <- as.Date("2027-01-01")    # Brent shock starts in 2027Q1
oil_shock_size <- 50                       # permanent rise in Brent, in %
