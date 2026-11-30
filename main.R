# main.R ---------------------------------------------------------------------
# Swiss CPI inflation forecast, 2026Q4-2029Q3 (Economic Forecasting, Project 2)
#
# Runs the whole project in order. Open Forecasting.Rproj, then run this file:
#   source("main.R")
# All model parameters (samples, horizon, model of each block, simulations,
# oil scenario) are in R/parameters.R. Change them there and nowhere else.

library(here)
library(tidyverse)

# Data: what to re-run before the models
refresh_raw  <- FALSE   # TRUE: download the latest releases into RAW_DATA/
run_cleaning <- FALSE   # TRUE: re-run 01 and 02 (DTA_CLEAN/ is already committed)

if (run_cleaning) {
  source(here("Scripts", "01_load_data.R"))
  # The cleaning is a Quarto notebook: extract its R code and run it
  source(knitr::purl(here("Scripts", "02_dta_cleaning.qmd"),
                     output = tempfile(fileext = ".R"), quiet = TRUE))
}

# Estimation, forecast and evaluation are Quarto notebooks: extract their R
# code and run it. Each one reads R/parameters.R itself. 03 (descriptive
# analysis and model selection) is not run here: it chose the models written
# in R/parameters.R.
source(knitr::purl(here("Scripts", "04_model_estimation.qmd"),   # estimates and residual checks
                   output = tempfile(fileext = ".R"), quiet = TRUE))
source(knitr::purl(here("Scripts", "05_forecasting.qmd"),        # forecast, fan chart
                   output = tempfile(fileext = ".R"), quiet = TRUE))
source(knitr::purl(here("Scripts", "06_evaluation.qmd"),         # out-of-sample evaluation
                   output = tempfile(fileext = ".R"), quiet = TRUE))
