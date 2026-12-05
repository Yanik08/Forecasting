# main.R ---------------------------------------------------------------------
# Swiss CPI inflation forecast, 2026Q4-2029Q3 (Economic Forecasting, Project 2)
#
# Runs the whole project in order. Open Forecasting.Rproj, then run:
#   source("main.R")
# Packages, functions and all settings are in R/setup.R, which every
# script loads itself. 01 is an R script, 02-06 are Quarto notebooks.

source(here::here("R", "setup.R"))

# 02-06 are notebooks: run_notebook() extracts their R code with
# knitr::purl() and runs it. print.eval = TRUE prints every result, as in
# the notebooks, so the ggplot charts and the tables are shown too.
run_notebook <- function(file) {
  source(knitr::purl(here("scripts", file), output = tempfile(fileext = ".R"), quiet = TRUE),
         print.eval = TRUE)
}

# TRUE: re-run 01 and 02 (data/processed/ is committed, so FALSE is enough
# to reproduce the results)
run_cleaning <- FALSE

if (run_cleaning) {
  run_notebook("02_dta_cleaning.qmd")          # runs 01 (raw data), then the cleaning
}
run_notebook("03_descriptive_analysis.qmd")    # descriptive analysis, model selection
run_notebook("04_model_estimation.qmd")        # estimates and residual checks
run_notebook("05_evaluation.qmd")              # out-of-sample evaluation
run_notebook("06_forecasting.qmd")             # forecast, density, fan chart
