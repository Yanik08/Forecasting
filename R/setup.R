# setup.R --------------------------------------------------------------------
# Packages, functions and settings of the project, in one place. Every script
# (01-06) starts with source(here::here("R", "setup.R")), so each one can be
# run or rendered on its own; main.R runs them all in order.
# Change the settings here and nowhere else.


# Packages -------------------------------------------------------------------
# Stop with a clear message if a package is missing (install them once with
# the install.packages() line in the README)
packages <- c("here", "tidyverse", "readxl", "urca", "tseries", "lmtest",
              "seasonal", "curl", "jsonlite", "knitr")
missing  <- packages[!vapply(packages, requireNamespace, logical(1), quietly = TRUE)]
if (length(missing) > 0) {
  stop("Please install the missing packages: ", paste(missing, collapse = ", "))
}

library(here)       # paths relative to the project folder
library(tidyverse)  # data handling (dplyr, tidyr, readr, ...) and ggplot2
library(readxl)     # Excel raw files (01)
library(urca)       # unit-root tests and Engle-Granger cointegration test (03)
library(tseries)    # jarque.bera.test() (03, 04)
library(lmtest)     # grangertest() (03)
# Called with :: where they are used: seasonal (X-13), curl and jsonlite
# (downloads in 01), knitr (main.R runs the notebooks with knitr::purl()).

here::i_am("R/setup.R")


# Functions ------------------------------------------------------------------
source(here("R", "functions_data.R"))        # download, cleaning, load_quarterly()
source(here("R", "functions_seasonal.R"))    # seasonality test, X-13
source(here("R", "functions_models.R"))      # model selection, ARIMA, oil ECM
source(here("R", "functions_forecast.R"))    # point forecasts, aggregation
source(here("R", "functions_evaluation.R"))  # Ljung-Box, Newey-West, MZ, DM, efficiency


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
# Orders and drivers selected by BIC in scripts/03_descriptive_analysis.qmd,
# section 5.
#
# dummies: each is c(from, to). It shifts quarterly growth during that
#   period only and is zero in the forecast (see fit_arima() in
#   R/functions_models.R).
#   - strong_franc: the strong-franc period 2009Q1-2016Q4 (imported goods);
#   - outlier_...:  one quarter (from = to) where X-13 detects a level shift.
#     Without these, normality of the residuals is rejected (lecture,
#     section 2.2.4: outliers are handled with dummy variables).
#
# driver: an external variable (data/processed/drivers.csv, built in 02), lagged:
#   driver_lags = L: its changes lagged 1 to L quarters, one coefficient each;
#   driver_sum  = K: its change over the previous K quarters, one coefficient.
#   driver_path: its path in the forecast. "level" (default) = held at its
#   last value; "mean" = grows at its average quarterly change since 2000
#   (used for price indices: holding them would mean zero foreign inflation).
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
