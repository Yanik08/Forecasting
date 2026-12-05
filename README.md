# Swiss CPI inflation: bottom-up forecast

## 1 Introduction

The project forecasts Swiss year-on-year CPI inflation for 2026Q4–2029Q3. Headline CPI is split into four blocks (oil products, rents, imported goods excl. oil, domestic goods excl. rents), each block is forecast with its own model, and the blocks are aggregated back with the CPI weights. It uses the following files:

1)  `R/setup.R`: packages, functions and all the settings that the user can change.
2)  `R/functions_*.R`: the functions (data, seasonality, models, forecasts, evaluation).
3)  `scripts/01_load_data.R` to `scripts/06_forecasting.qmd`: the steps of the analysis.
4)  `main.R`: runs the scripts in order.

To run the project, open `Forecasting.Rproj` and run `source("main.R")`. Every script sources `R/setup.R` itself, so each one can also be run or rendered on its own. The recursive evaluation (05) takes a few minutes. Required packages:

``` r
install.packages(c("here", "readxl", "curl", "jsonlite", "seasonal", "urca",
                   "ggplot2", "knitr"))
```

The computations are written in base R (loops, `lm()`, `arima()`) and the tests are coded by hand. Packages are used only for paths (here), Excel files (readxl), downloads (curl, jsonlite), X-13 (seasonal), the unit-root tests and their critical values (urca), the report figures (ggplot2) and `main.R` (knitr).

## 2 Settings: `R/setup.R`

All settings are entered here; no other script needs to be changed.

- `refresh_raw`: `TRUE` downloads the latest release of every series into `data/raw/` (`FALSE`, the default, uses the files already there).
- `start_estimation`: first quarter used by the models (2000Q1).
- `first_origin`: first origin of the out-of-sample evaluation (2012Q4).
- `fcst_horizon`: forecast horizon in quarters (12).
- `arima_specs`: the model of each ARIMA block, selected in 03:
  - `order`: ARIMA(p,1,q), always with drift;
  - `dummies`: list of `c(from, to)` periods (zero in the forecast);
  - `driver`: external variable from `data/processed/drivers.csv`, entered either as `driver_lags = L` (changes lagged 1 to L quarters) or `driver_sum = K` (change over the previous K quarters);
  - `driver_path`: path of the driver in the forecast, `"level"` (held at its last value, default) or `"mean"` (grows at its average change since 2000).
  - `headline` and `headline_ar1` are the benchmarks of 05.
- `oil_shock_date`, `oil_shock_size`: the oil scenario of 06 (Brent +50 % from 2027Q1).

`main.R` has one more switch, `run_cleaning`: `TRUE` re-runs 01 and 02. The cleaned data in `data/processed/` are committed, so `FALSE` reproduces our results.

Models currently set:

| Block | Model | Driver | Dummies |
|------------------|------------------|------------------|------------------|
| oil products | Engle-Granger ECM | Brent (USD), CHF/USD, trend | none |
| rents | ARIMA(3,1,0) | mortgage rate, lags 1–2 | 2000Q4 |
| imported excl. oil | ARIMA(2,1,0) | euro-area goods prices in CHF, lag 1 | strong franc 2009Q1–2016Q4, 2011Q4 |
| domestic excl. rents | ARIMA(1,1,0) | euro-area HICP, change over 4 quarters | 2023Q1 |

The oil ECM is set in `fit_ecm()`, not in `arima_specs`.

## 3 Functions

No changes by the user are needed in these files.

### 3.1 `R/functions_data.R`

- `log100(x)`, `year_of(date)`, `month_of(date)`, `quarter_of(date)`, `quarter_start(date)`, `lag_k(x, k)`: small helpers (100 × log, parts of a date, first day of the quarter, value k periods earlier).
- `write_data(data, file)`, `read_data(file)`: write and read the CSV files of `data/processed/` and `output/` (numbers with 17 digits, so they are read back exactly).
- `raw(file)`, `needs_download(file)`: path of a raw file; whether it must be downloaded (missing or `refresh_raw = TRUE`).
- `download_raw(url, dest, source)`: downloads a file unchanged and records it in `data/raw/download_log.csv`.
- `bfs_latest(bfs_number)`, `snb_url(cube, from, dim_sel)`, `eurostat_url(dataset, key)`: download links for the BFS, the SNB data portal and Eurostat.
- `read_snb(path)`, `read_seco_q(path, sheet)`, `read_cpi_weights(path, sheet)`: read the SNB CSV files, the SECO GDP workbook and the BFS weight workbook (one sheet per basket).
- `month_date(x)`, `excel_date(x)`, `percent(x)`: convert "2026-11" month labels, Excel date numbers and rates written as text ("1,25 %").
- `to_wide(date, series, value)`: one column per series.
- `check_series(data, by)`: period, missing values, duplicated and missing dates of a cleaned series.
- `to_quarterly(date, value)`: quarterly averages of a monthly series (complete quarters only).
- `load_quarterly(start)`: the quarterly data used by 03–06 (100 × log of each index, block weights, drivers).
- `latest_weights(hist)`: block weights of the last observed year.

### 3.2 `R/functions_seasonal.R`

- `seasonal_test(date, qoq)`: regresses quarterly inflation on quarter dummies; F-test of equal means, computed from the R².
- `x13_adjust(index, start_date, h)`: X-13ARIMA-SEATS (log transformation, other defaults). Returns the adjusted series `sa` and the seasonal component for the next h quarters `sf_fc`.

### 3.3 `R/functions_models.R`

- `make_xreg(data, dummies, driver, form)`: regressor matrix (dummies and driver).
- `arima_drift(y, p, q, X)`: ARIMA(p,1,q) with drift.
- `select_arima(y, data, dummies, driver, forms, max.p, max.q)`: estimates p = 0..3, q = 0..2 for every form of the driver of one block and returns AIC, BIC (computed by formula) and the Ljung-Box p-value of each model.
- `ecm_formula(L)`: short-run equation of the ECM with L lags.
- `fit_arima(y, spec, dates, data)`: estimates one block with its `arima_specs` entry (drift, cumulated dummies, lagged driver levels as `xreg`).
- `driver_future(fit, h)`, `arima_newxreg(fit, n, h)`: regressors over the forecast horizon.
- `arima_coefs(fit)`: AR, MA, drift, dummy and driver coefficients in the notation of the documentation.
- `fit_ecm(oil, brent, usd)`: Engle-Granger two-step estimation (long-run relation with a trend, then the ECM with one lag).

### 3.4 `R/functions_forecast.R`

The forecasts are point forecasts (future shocks set to zero), written as loops.

- `arima_forecast(fit, y, h)`: forecast log levels of an ARIMA block.
- `ecm_forecast(fit, h, brent_fc, usd_fc)`: forecast log levels of oil products.
- `random_walk(x, h)`: driver held at its last value.
- `yoy_forecast(y_hist, y_fc)`: year-on-year inflation over the horizon.
- `aggregate_headline(hist, fc_dates, fc_y, w)`: aggregates the blocks to headline inflation, chain-linked at Q4 as the BFS does.
- `fit_blocks(hist, H, specs)`: X-13 on each block, then estimation of the four models.
- `forecast_point(hist, H, specs)`: forecast of the four blocks, seasonal component added back, aggregation to headline year-on-year inflation. Used by 05 and 06.

### 3.5 `R/functions_evaluation.R`

The tests are written by hand.

- `newey_west(fit, lag)`: Newey-West covariance matrix (Bartlett weights).
- `wald_hac(fit, R, r, h)`: Wald test of R b = r with Newey-West errors, h − 1 lags.
- `ljung_box(x, m, fitdf)`: Ljung-Box test of white noise.
- `jarque_bera(x)`: Jarque-Bera test of normality.
- `granger_test(y, x, L)`: Granger causality F-test (does x help predict y).
- `weak_efficiency(e, h, lags)`: fits an MA(h−1) to the errors and tests its residuals with Ljung-Box.
- `dm_test(e1, e2, h, loss)`: Diebold-Mariano test of equal accuracy.

## 4 Scripts

### 4.1 `01_load_data.R`

Downloads every raw file into `data/raw/` (only if missing, unless `refresh_raw = TRUE`) and reads it: CPI indices and weights (BFS), GDP (SECO), exchange rates, policy rates and variable mortgage rate (SNB), Brent (EIA), euro-area HICP and goods prices (Eurostat), unemployment (BFS). The mortgage reference rate (BWO) is published only as a web table, so `bwo_reference_rate.xlsx` was copied from <https://www.bwo.admin.ch/de/entwicklung-referenzzinssatz-und-durchschnittszinssatz>; it is the only raw file not downloaded by 01.

### 4.2 `02_dta_cleaning.qmd`

Cleans each series, builds the two blocks the BFS does not publish (imported excl. oil, domestic excl. rents) from the published aggregates and weights, recovers the domestic and imported weights before 2016, builds the drivers (mortgage rate, euro-area prices) and converts everything to quarterly averages in `data/processed/`.

### 4.3 `03_descriptive_analysis.qmd`

1.  Overview of the series. 2. Descriptive statistics. 3. Seasonality test and X-13 adjustment. 4. Stationarity (ADF, KPSS). 5. Model selection for the ARIMA blocks (BIC among models with white-noise residuals). 6. Model selection for oil products (long-run relation, Engle-Granger cointegration test, exogeneity of Brent and CHF/USD, ECM lags).

### 4.4 `04_model_estimation.qmd`

1.  Estimation of the four blocks. 2. ARIMA coefficients and residual checks (Ljung-Box, Jarque-Bera, ARCH). 3. Oil ECM and its residual checks. 4. Check that `arima_forecast()` gives the same forecast as `predict()`. 5. Check that the aggregation reproduces published headline inflation.

### 4.5 `05_evaluation.qmd`

1.  Recursive forecasts: at every origin from 2012Q4 to 2026Q2, X-13 and all models are re-run on the data up to that origin (expanding window, revised data) and forecast 1–12 quarters ahead; benchmarks are ARIMA(0,1,1) and AR(1) on headline CPI, random walk and the historical mean. 2. Spaghetti chart. 3. Absolute standards: Mincer-Zarnowitz, unbiasedness, strong and weak efficiency. 4. Relative standards: MSFE and MAFE ratios, Diebold-Mariano.

### 4.6 `06_forecasting.qmd`

1.  Point forecast of each block and of headline inflation. 2. Density forecast: normal around the point forecast with the variance of the out-of-sample errors of 05 at each horizon (68 % and 90 % bands). 3. Oil price scenario. 4. Fan chart.

05 runs before 06 because the density forecast uses the errors of 05.

## 5 Outputs

- `output/`: estimates (`estimates_arima.csv`, `estimates_ecm.csv`), the aggregation check, evaluation results (`eval_*.csv`) and forecasts (`forecast_blocks.csv`, `forecast_headline.csv`).
- `figures/`: spaghetti chart, error variance by horizon, cumulative loss against the AR(1), fan chart.

## 6 Annex: code quiz

`quiz/code_quiz.html` and `quiz/mock_exams.html` (whole code), `quiz/functions_quiz.html` and `quiz/functions_mock_exams.html` (our functions in `R/` only) are study material for the oral and not part of the analysis. `python3 quiz/build.py` rebuilds them after the code changes.
