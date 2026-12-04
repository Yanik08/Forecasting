# Forecasting

Economic Forecasting for Decision Making (MSc, HEC Lausanne), Project 2: Swiss CPI inflation.

We forecast Swiss year-on-year CPI inflation for 2026Q4–2029Q3 (12 quarters), with a point
forecast, a density forecast, an oil-price scenario and a pseudo out-of-sample evaluation.
Headline CPI is split into four blocks (oil products, rents, imported goods excl. oil,
domestic goods excl. rents); each block is forecast with its own model and the blocks are
aggregated back to headline CPI with the CPI weights.

## How to run

1. Open `Forecasting.Rproj` in RStudio (so that all paths start from the project folder).
2. Install the packages, once (`R/setup.R` stops with a message if one is missing):
   ```r
   install.packages(c("here", "tidyverse", "readxl", "urca", "tseries", "lmtest",
                      "seasonal", "curl", "jsonlite", "knitr"))
   ```
3. Run `source("main.R")`.

`main.R` loads `R/setup.R` (packages, functions in `R/`, all settings) and runs the
scripts in `scripts/` in order: 03 (descriptive analysis and model selection), 04
(estimation), 05 (evaluation) and 06 (forecast). 05 runs before 06 because the density
forecast uses the out-of-sample errors of 05. Tables are written to `output/` and figures
to `figures/`. By default it uses the cleaned data already in `data/processed/`; 01 and 02
are run only when `run_cleaning <- TRUE` in `main.R`.

`01_load_data.R` is an R script; 02–06 are Quarto notebooks (`main.R` extracts their R
code with `knitr::purl()` and runs it). Every script starts with
`source(here::here("R", "setup.R"))`, so each one can also be run on its own, chunk by
chunk, or rendered to HTML with the **Render** button. 02 starts by running 01, whose
data it cleans; 06 reads the forecast errors written by 05 in `output/`.

## How to update the data

1. Set `refresh_raw <- TRUE` in `R/setup.R` and `run_cleaning <- TRUE` in `main.R`.
2. Run `source("main.R")`. Script 01 downloads the latest release of every series into
   `data/raw/` (each download is recorded with its source, link and date in
   `data/raw/download_log.csv`), script 02 rebuilds `data/processed/`, then 03–06 re-run.
3. Set both switches back to `FALSE`.

One series needs a manual step: the **mortgage reference rate (BWO)**. The Federal Office
for Housing publishes it only as a table on its web page
(<https://www.bwo.admin.ch/de/entwicklung-referenzzinssatz-und-durchschnittszinssatz>),
with no file to download and no API. We therefore copied the table by hand into
`bwo_reference_rate.xlsx`, without changing any value. It is the only raw file that is not
downloaded by `01_load_data.R`. When the table was pasted, Excel turned whole rates such as
"2 %" into the number 0.02; `percent()` in `R/functions_data.R` converts both formats back to
percent. To update it, add the new rows of the web table at the top of the file.

To extend the forecast to a later quarter, check the settings in `R/setup.R` (horizon, start
of the evaluation), and check in `scripts/03_descriptive_analysis.qmd` that the model choice
is unchanged.

## Project structure

```
Forecasting/
|-- Forecasting.Rproj
|-- main.R                           # main file: runs 01-06 in order
|-- README.md
|-- R/
|   |-- setup.R                      # packages, functions, all settings (loaded by every script)
|   |-- functions_data.R             # download helpers, cleaning helpers, load_quarterly()
|   |-- functions_seasonal.R         # seasonality test, X-13 adjustment
|   |-- functions_models.R           # model selection, ARIMA with dummies and driver, oil ECM
|   |-- functions_forecast.R         # forecast loops, aggregation to headline CPI
|   `-- functions_evaluation.R       # Ljung-Box, Newey-West, Wald, weak efficiency, Diebold-Mariano
|-- scripts/
|   |-- 01_load_data.R               # downloads the raw data and reads it into R
|   |-- 02_dta_cleaning.qmd          # cleaning, CPI blocks, weights, drivers, quarterly data
|   |-- 03_descriptive_analysis.qmd  # descriptive analysis and model selection
|   |-- 04_model_estimation.qmd      # estimation, coefficients, residual checks
|   |-- 05_evaluation.qmd            # recursive forecasts, spaghetti chart, evaluation tests
|   `-- 06_forecasting.qmd           # point forecast, density forecast, oil scenario, fan chart
|-- data/
|   |-- raw/                         # raw files exactly as downloaded, never edited
|   `-- processed/                   # cleaned quarterly data (written by 02)
|-- output/                          # tables (csv, written by 04-06)
|-- figures/                         # charts (png, written by 05-06)
`-- report/                          # reports and meeting material (not run by main.R)
```

### What each script does

| Script | Purpose |
|---|---|
| `main.R` | Main file. Runs the scripts in order (01–02 only if `run_cleaning = TRUE`). |
| `R/setup.R` | Loads the packages and the functions in `R/`, and sets every setting of the project (samples, horizon, model of each block, oil scenario). Change settings here only. Every script loads it. |
| `R/functions_data.R` | Download a file and record it in the download log, read the raw formats (SNB, SECO, BFS weights), monthly to quarterly averages, and `load_quarterly()`, which loads the cleaned data used by the models. |
| `R/functions_seasonal.R` | Seasonality F-test on quarter dummies, X-13 adjustment with the forecast of the seasonal component. |
| `R/functions_models.R` | Model selection grid (03), ARIMA estimation with dummies and external driver (`fit_arima()`), Engle-Granger ECM for oil (`fit_ecm()`). |
| `R/functions_forecast.R` | Our own forecast loops (`arima_paths()`, `ecm_paths()`), y-o-y inflation, aggregation to headline CPI with the chained weights, one full forecast from an origin (`forecast_point()`). |
| `R/functions_evaluation.R` | Tests coded by hand: Ljung-Box (also used on the model residuals in 03 and 04), Newey-West covariance, Wald test, weak efficiency, Diebold-Mariano. |
| `01_load_data.R` | Downloads every raw series from its official source (if missing or `refresh_raw = TRUE`) and reads it into R. |
| `02_dta_cleaning.qmd` | Cleans every series, builds the four CPI blocks and their weights, builds the external drivers (`data/processed/drivers.csv`) and converts everything to quarterly data. |
| `03_descriptive_analysis.qmd` | Plots and descriptive statistics, seasonality tests and X-13 adjustment, unit-root tests, selection of the ARIMA orders and drivers by BIC, Engle-Granger cointegration test, exogeneity of the oil drivers (Granger causality) and lag choice for the oil ECM. Writes no file: the chosen models are set in `main.R`. |
| `04_model_estimation.qmd` | Estimates the chosen models on 2000Q1–2026Q3, reports coefficients and residual checks (Ljung-Box, Jarque-Bera, ARCH), checks our forecast loops against R's `predict()` and the re-aggregation of headline CPI. |
| `05_evaluation.qmd` | Recursive out-of-sample forecasts from 2012Q4 to 2026Q2 (1–12 quarters ahead) for our model and four benchmarks; spaghetti chart; absolute standards (Mincer-Zarnowitz, unbiasedness, strong and weak efficiency) and relative standards (MSFE and MAFE ratios, Diebold-Mariano, cumulative loss against the AR(1)). |
| `06_forecasting.qmd` | Point forecast for 2026Q4–2029Q3, out-of-sample density forecast, oil-price scenario and fan chart. |
| `report/eval_table.R` | Formats the evaluation results of 05 into the evaluation table (`report/eval_table.pdf`). |

## Models

All blocks use y = 100 × log(index) on 2000Q1–2026Q3, so Δy is quarter-on-quarter inflation
in % and y_t − y_{t−4} is y-o-y inflation. Each block is seasonally adjusted with
X-13ARIMA-SEATS; the models are estimated on the adjusted series, and the seasonal component
forecast by X-13 is added back. Rents show no seasonality and are not adjusted. The models
were selected in `scripts/03_descriptive_analysis.qmd` and are set in `R/setup.R`.

| Block | Model (on the adjusted series) | External driver | Dummies |
|---|---|---|---|
| Oil products | Error-correction model (Engle-Granger), 1 lag | Brent (USD), CHF per USD, linear trend | – |
| Rents | ARIMA(3,1,0) with drift | Mortgage rate, changes lagged 1 and 2 quarters | 2000Q4 |
| Imported excl. oil | ARIMA(2,1,0) with drift | Euro-area goods prices in CHF, change lagged 1 quarter | strong franc 2009Q1–2016Q4, 2011Q4 |
| Domestic excl. rents | ARIMA(1,1,0) with drift | Euro-area inflation over the previous four quarters | 2023Q1 |
| CPI weights | Last observed weights held fixed | – | – |

- **Dummies** shift quarterly growth during their period only and are zero in the forecast.
  The one-quarter dummies correct the outliers detected by X-13 (normality of the residuals).
- **Point forecast:** each model is iterated forward with our own loops (future shocks set
  to zero). Brent, USD/CHF and the mortgage rate are held at their last value; the
  euro-area price indices grow at their average quarterly change since 2000.
- **Density forecast:** out-of-sample density (course, section 2.5.2): at each horizon,
  a normal distribution around the point forecast whose variance is the variance of our
  past out-of-sample forecast errors (05). Bands: point ± 1 s.d. (68 %) and
  ± 1.645 s.d. (90 %).
- **Scenario:** a permanent 50 % rise in Brent from 2027Q1.
- **Evaluation:** recursive (expanding-window) forecasts; at each origin X-13 and all
  models are re-run on the data available at that date. Benchmarks: AR(1) and ARIMA(0,1,1)
  on adjusted headline CPI, random walk and historical mean of y-o-y inflation.

## Outputs

| File | Content |
|---|---|
| `output/estimates_arima.csv`, `output/estimates_ecm.csv` | Estimated coefficients and residual checks |
| `output/reaggregation_check.csv` | Published vs rebuilt headline y-o-y inflation |
| `output/forecast_headline.csv` | Point forecast, 5/16/50/84/95 % quantiles, oil scenario |
| `output/forecast_blocks.csv` | Point forecast of each block (y-o-y, %) |
| `output/eval_forecasts.csv` | All recursive forecasts and outcomes |
| `output/eval_absolute.csv` | Absolute standards by horizon (statistics and p-values) |
| `output/eval_relative.csv` | MSFE and MAFE ratios and Diebold-Mariano tests by horizon and benchmark |
| `figures/fan_chart_headline.png` | Fan chart with the oil scenario |
| `figures/spaghetti_headline.png` | Recursive forecasts against the outcome, AR(1) benchmark and our model side by side |
| `figures/error_variance_by_h.png` | Variance of the forecast errors by horizon |
| `figures/cumulative_loss_ar1.png` | Cumulative squared-error difference, our model minus the AR(1), at h = 1, 4 and 8 |

## Data

All raw files are in `data/raw/`, exactly as downloaded. Loading and cleaning are done
entirely in R (01 and 02).

| File | Source | Series | Used by the models |
|---|---|---|---|
| `bfs_cpi_LIK25B25.xlsx` | BFS (FSO), DAM API | CPI detailed indices since 1982, BFS no. su-d-05.02.66 | Yes: the four blocks |
| `bfs_cpi_weights.xlsx` | BFS (FSO), DAM API | CPI weights of all baskets since 1914, BFS no. su-d-05.02.90 | Yes: aggregation |
| `eia_brent_RBRTEm.xls` | U.S. EIA, direct download | Brent spot price, USD per barrel, monthly (`RBRTE`, the source of FRED's `MCOILBRENTEU`) | Yes: oil |
| `snb_fx_devkum.csv` | SNB data portal | Exchange rates CHF per USD and per EUR (cube `devkum`) | Yes: oil (USD), imported (EUR) |
| `eurostat_hicp_ea.csv` | Eurostat API, CSV (`prc_hicp_minr`) | Euro-area HICP, all items | Yes: domestic |
| `eurostat_hicp_ea_goods.csv` | Eurostat API, CSV (`prc_hicp_minr`) | Euro-area HICP, goods | Yes: imported |
| `snb_variable_mortgage_zikrepro.csv` | SNB data portal | Variable mortgage rate (cube `zikrepro`), used until 2008Q3 | Yes: rents |
| `bwo_reference_rate.xlsx` | Federal Office for Housing (BWO), web table copied by hand (see above) | Mortgage reference rate, used from 2008Q4 | Yes: rents |
| `seco_qna_p_cssa.xlsx` | SECO | Quarterly GDP | No (context) |
| `snb_policy_rates_snboffzisa.csv` | SNB data portal | SNB policy rate (cube `snboffzisa`) | No (context) |
| `bfs_unemployed_by_canton.csv` | BFS (source SECO), DAM API | Registered unemployed by canton | No (context) |

## R packages

`here`, `tidyverse`, `knitr` (runs the notebooks from `main.R`); `readxl`, `jsonlite`,
`curl` (data download and reading); `seasonal` (X-13ARIMA-SEATS; installs
`x13binary`); `urca` (unit-root tests, Engle-Granger cointegration test); `tseries` (Jarque-Bera);
`lmtest` (Granger causality in 03).
