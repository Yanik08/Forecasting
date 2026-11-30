# Model helpers ------------------------------------------------------------
# Used by Scripts/04_model_estimation.qmd, 05_forecasting.qmd and 06_evaluation.qmd.
#
# Notation follows the model doc ("Model Specifications by Block"):
#   y = 100 * log(index), so diff(y) is quarter-on-quarter inflation in %
#   and y_t - y_{t-4} is year-on-year inflation in % (log approximation).
#   T = last observed quarter (the forecast origin), h = 1, ..., H.
#
# All forecast functions return a matrix with one row per horizon and one
# column per path. With zero shocks and one column you get the point
# forecast (the optimal forecast derived in the doc); with random shocks and
# many columns you get simulated paths for the density forecast.
#
# Seasonality: every block is seasonally adjusted with X-13ARIMA-SEATS
# (x13_adjust), the models are estimated and forecast on the adjusted
# series, and the seasonal component forecast by X-13 is added back before
# aggregating to headline CPI. Same choice as in 03_descriptive_analysis.qmd.

library(here)
library(tidyverse)

log100 <- function(x) 100 * log(x)

# The four blocks, always in this order
block_names <- c("oil", "rent", "imp_xoil", "dom_xrent")


# 1. Data --------------------------------------------------------------------

# Quarterly data from `start`, with the block weights (in % of the basket),
# the external drivers and the log variables used by the models.
load_quarterly <- function(start) {
  # Weights: one row per year (published from 2016, recovered before), joined
  # by year. We take them from cpi_weights_full.csv rather than from
  # quarterly_data.csv, because the cleaning notebook writes
  # quarterly_data.csv without weight columns.
  weights <- read_csv(here("DTA_CLEAN", "cpi_weights_full.csv"), show_col_types = FALSE)
  weights <- select(weights, year, w_rent, w_oil, w_domestic, w_imported)

  # External drivers of the ARIMA blocks (built in 02_dta_cleaning.qmd), with
  # their lagged levels x_l1, ..., x_l4. The lags are computed on the full
  # driver series before the sample is cut, so that the first quarters of the
  # sample have their lags.
  drivers <- read_csv(here("DTA_CLEAN", "drivers.csv"), show_col_types = FALSE)
  drivers <- arrange(drivers, date)
  for (v in c("mortgage_rate", "hicp_ea", "ea_goods_chf")) {
    for (k in 1:4) {
      drivers[[paste0(v, "_l", k)]] <- lag(drivers[[v]], k)
    }
  }

  data <- read_csv(here("DTA_CLEAN", "quarterly_data.csv"), show_col_types = FALSE)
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


# 2. Seasonal adjustment (X-13) ----------------------------------------------

# X-13ARIMA-SEATS on one quarterly price index. We impose the log
# transformation (we model logs) and keep the other defaults: automatic
# ARIMA model, automatic outlier detection, SEATS decomposition. X-13 also
# forecasts the seasonal component h quarters ahead (seats.appendfcst).
# Returned on the log x 100 scale:
#   sa:    seasonally adjusted series = 100 * log(index) - seasonal component
#   sf_fc: seasonal component for the next h quarters (zero if X-13 finds
#          no seasonality, as for rents)
x13_adjust <- function(index, start_date, h) {
  start <- c(year(start_date), quarter(start_date))
  m <- suppressMessages(seasonal::seas(ts(index, start = start, frequency = 4),
                                       transform.function = "log", seats.appendfcst = "yes",
                                       forecast.maxlead = h, seats.save = "s10"))
  s10 <- suppressMessages(seasonal::series(m, "s10"))   # seasonal factors (NULL if none)
  n   <- length(index)
  if (is.null(s10)) sf <- rep(0, n + h)
  else              sf <- 100 * log(as.numeric(s10))[1:(n + h)]
  list(model = m, sa = log100(index) - sf[1:n], sf_fc = sf[n + 1:h])
}


# 3. ARIMA blocks ------------------------------------------------------------

# ARIMA(p,1,q) with drift, on the seasonally adjusted log level y.
# The drift enters as a linear trend in levels (xreg = 1, 2, ..., n), which
# after differencing is the constant mu of the doc: (diff(y) - mu) is ARMA.
#
# Dummies (optional): spec$dummies = list(name = c(from, to), ...).
# Each dummy shifts mean growth by delta during its period. It enters in
# levels as the cumulated dummy, so that after differencing it is D_t = 1
# inside the period and 0 outside:
#   diff(y)_t = mu + sum_k delta_k * D_kt + ARMA.
# Two uses (see R/parameters.R):
#   - period dummy: imported goods excl. oil, strong franc 2009Q1-2016Q4;
#   - impulse dummy (from = to, one quarter): the outlier of each block,
#     where X-13 detects a level shift (2000Q4 rents, 2011Q4 imported,
#     2023Q1 domestic). One quarter in growth, a level shift in levels.
# As for all outlier dummies, D = 0 in the forecast, so the forecast grows
# at mu only. A dummy whose period is not in the sample (early origins of
# the recursive evaluation) is left out.
# `dates` are the quarters of y, needed to place the dummies.
#
# External driver (spec$driver = column name, spec$driver_lags = L,
# optional): the lagged changes of the driver enter the growth equation,
#   diff(y)_t = mu + ... + b_1 dx_{t-1} + ... + b_L dx_{t-L} + ARMA.
# They enter in levels as the lagged levels x_{t-1}, ..., x_{t-L} (columns
# x_l1, ..., x_lL of `data`), which arima() differences together with y.
# Lagged values only, so the first quarters of the forecast use observed
# changes of the driver.
#
# Alternative form (spec$driver_sum = K, instead of driver_lags): one
# regressor, the sum of the lagged levels x_{t-1} + ... + x_{t-K}, whose
# change is the K-quarter change of the driver lagged once:
#   diff(y)_t = mu + ... + b (x_{t-1} - x_{t-1-K}) + ARMA.
# With K = 4 this is the driver's year-on-year change of the previous
# quarter, with a single coefficient.
#
# Future path of the driver (spec$driver_path, optional):
#   "level" (default): held at its last observed value (random walk), as for
#                      Brent and the exchange rate;
#   "mean":            grows at its average quarterly change over the
#                      estimation sample. Used for price indices (euro-area
#                      prices), whose level trends up: holding the level would
#                      mean zero foreign inflation over the whole horizon.
# `data` is the data frame the series comes from (needed for the driver).
#
# Estimation by maximum likelihood (arima, CSS for starting values); if that
# fails to converge in a short recursive sample, fall back to CSS.
fit_arima <- function(y, spec, dates = NULL, data = NULL) {
  xreg <- cbind(drift = 1:length(y))

  # Dummies: one column per dummy, named as in R/parameters.R
  dummy_growth <- NULL                    # n x k matrix of D_t, one column per dummy
  for (name in names(spec$dummies)) {
    period <- spec$dummies[[name]]
    D <- as.numeric(dates >= as.Date(period[["from"]]) & dates <= as.Date(period[["to"]]))
    if (sum(D) > 0) {                     # only if the period is in the sample
      xreg <- cbind(xreg, cumsum(D))
      colnames(xreg)[ncol(xreg)] <- name
      dummy_growth <- cbind(dummy_growth, D)
      colnames(dummy_growth)[ncol(dummy_growth)] <- name
    }
  }

  # Driver: its lagged levels (or their sum), named driver_l1, driver_l2, ...
  driver_levels <- NULL
  if (!is.null(spec$driver)) {
    if (is.null(spec$driver_sum)) K <- spec$driver_lags
    else                          K <- spec$driver_sum
    driver_levels <- as.matrix(data[, paste0(spec$driver, "_l", 1:K)])
    if (!is.null(spec$driver_sum)) driver_levels <- cbind(rowSums(driver_levels))
    colnames(driver_levels) <- paste0("driver_l", 1:ncol(driver_levels))
    xreg <- cbind(xreg, driver_levels)
  }

  # do.call() stores the data itself in the fitted call (fit$call), which
  # predict() needs to rebuild the regressors (check in 04, section 4)
  args <- list(x = y, order = spec$order,
               seasonal = list(order = c(0, 0, 0), period = 4), xreg = xreg)
  fit <- tryCatch(do.call(arima, args),
                  error = function(e) do.call(arima, c(args, method = "CSS")))

  # Kept for the forecasts (arima_paths, arima_newxreg)
  fit$dummy_growth <- dummy_growth
  if (!is.null(spec$driver)) {
    n <- nrow(data)
    # driver level at t = 1..n (the lag-1 column shifted, plus the last level)
    fit$driver_x      <- c(data[[paste0(spec$driver, "_l1")]][-1], data[[spec$driver]][n])
    fit$driver_levels <- driver_levels
    fit$driver_K      <- K                                # number of lagged levels
    fit$driver_sum    <- !is.null(spec$driver_sum)        # TRUE: lags summed
    if (is.null(spec$driver_path)) fit$driver_path <- "level"
    else                           fit$driver_path <- spec$driver_path
  }
  fit
}

# Lagged levels of the driver for the h quarters after the sample: x_{T+j-k}
# is observed when T+j-k <= T. Afterwards it is held at its last value x_T
# ("level") or grows from x_T at its average quarterly change ("mean").
# With driver_sum, the K lagged levels are summed into the single regressor.
driver_future <- function(fit, h) {
  x <- fit$driver_x
  n <- length(x)
  K <- fit$driver_K
  if (fit$driver_path == "mean") g <- mean(diff(x), na.rm = TRUE)
  else                           g <- 0

  out <- matrix(NA, h, K)
  for (j in 1:h) {
    for (k in 1:K) {
      idx <- n + j - k                       # quarter of x_{T+j-k}
      if (idx <= n) out[j, k] <- x[idx]                  # observed
      else          out[j, k] <- x[n] + g * (idx - n)    # future
    }
  }
  if (fit$driver_sum) out <- cbind(rowSums(out))
  colnames(out) <- colnames(fit$driver_levels)
  out
}

# Regressors for the h quarters after the sample, as needed by predict():
# the drift continues (n + 1, ..., n + h), each cumulated dummy stays at its
# last value (D = 0 in the forecast), and the lagged levels of the driver
# follow driver_future().
arima_newxreg <- function(fit, n, h) {
  out <- cbind(drift = n + 1:h)
  D <- fit$dummy_growth
  if (!is.null(D)) {
    last <- matrix(colSums(D), h, ncol(D), byrow = TRUE)   # last value of each cumsum
    colnames(last) <- colnames(D)
    out <- cbind(out, last)
  }
  if (!is.null(fit$driver_levels)) out <- cbind(out, driver_future(fit, h))
  out
}

# Coefficients of a fitted ARIMA, in the notation of the doc:
#   x_t = a_1 x_{t-1} + ... + a_p x_{t-p} + eps_t + m_1 eps_{t-1} + ... + m_q eps_{t-q},
#   with x_t = diff(y)_t - mu - delta' D_t - beta' (change in driver lags).
arima_coefs <- function(fit) {
  cf <- coef(fit)
  p <- fit$arma[1]                         # number of AR terms
  q <- fit$arma[2]                         # number of MA terms
  a <- if (p > 0) unname(cf[paste0("ar", 1:p)]) else numeric(0)
  m <- if (q > 0) unname(cf[paste0("ma", 1:q)]) else numeric(0)
  # one delta per dummy, in the order of the columns of fit$dummy_growth
  delta <- if (is.null(fit$dummy_growth)) numeric(0) else unname(cf[colnames(fit$dummy_growth)])
  beta  <- unname(cf[grep("^driver_l", names(cf))])          # driver effects
  list(a = a, m = m, mu = unname(cf["drift"]), delta = delta, beta = beta)
}

# Optimal forecast (doc, section 3.2): iterate x forward, then cumulate back
# to log levels. `shocks` is an h x N matrix of future eps (zeros = point
# forecast: future shocks have expectation zero). Past values of x and of
# the residuals stay as observed, which is why eps_T matters for h = 1 when
# the model has an MA term.
# Returns an h x N matrix of forecast log levels y_{T+1}, ..., y_{T+h}.
arima_paths <- function(fit, y, h, shocks = matrix(0, h, 1)) {
  cf <- arima_coefs(fit)

  # Effect of the dummies on observed growth: delta inside each dummy period
  dummy_effect <- 0
  if (!is.null(fit$dummy_growth)) {
    dummy_effect <- drop(fit$dummy_growth[-1, , drop = FALSE] %*% cf$delta)
  }

  # Contribution of the driver to growth: beta' (change in the lagged
  # levels), observed in the sample and from driver_future() in the forecast
  driver_hist <- 0
  driver_fut  <- 0
  if (!is.null(fit$driver_levels)) {
    levels  <- rbind(fit$driver_levels, driver_future(fit, h))
    contrib <- as.numeric(diff(levels) %*% cf$beta)
    driver_hist <- contrib[1:(length(y) - 1)]
    driver_fut  <- contrib[length(y) - 1 + 1:h]
  }

  # Observed x and residuals (aligned with diff(y))
  x_hist <- diff(y) - cf$mu - dummy_effect - driver_hist
  e_hist <- as.numeric(residuals(fit))[-1]
  n_x <- length(x_hist)
  N   <- ncol(shocks)
  p   <- length(cf$a)
  q   <- length(cf$m)

  # One column per path: past values, then the h future quarters
  X <- matrix(c(x_hist, rep(0, h)), n_x + h, N)
  E <- matrix(c(e_hist, rep(0, h)), n_x + h, N)
  E[n_x + 1:h, ] <- shocks

  for (j in 1:h) {
    t  <- n_x + j
    ar <- 0
    ma <- 0
    if (p > 0) ar <- colSums(cf$a * X[t - 1:p, , drop = FALSE])
    if (q > 0) ma <- colSums(cf$m * E[t - 1:q, , drop = FALSE])
    X[t, ] <- ar + E[t, ] + ma
  }

  # q-q inflation forecasts (D = 0), then cumulated to log levels
  dy <- X[n_x + 1:h, , drop = FALSE] + cf$mu + driver_fut
  y[length(y)] + matrix(apply(dy, 2, cumsum), h, N)
}


# 4. Oil ECM -----------------------------------------------------------------

# Engle-Granger two-step estimation.
# Long run:  oil_t = b0 + b1 brent_t + b2 usd_t + delta t + ect_t
# Short run: d_oil_t = c + alpha ect_{t-1} + b0 d_brent_t + g0 d_usd_t
#                      + a1 d_oil_{t-1} + b1 d_brent_{t-1} + g1 d_usd_{t-1} + eps_t
fit_ecm <- function(oil, brent, usd) {
  trend <- 1:length(oil)
  lr  <- lm(oil ~ brent + usd + trend)
  ect <- unname(resid(lr))

  d_oil   <- c(NA, diff(oil))              # first differences
  d_brent <- c(NA, diff(brent))
  d_usd   <- c(NA, diff(usd))
  sr_data <- data.frame(d_oil      = d_oil,
                        ect_l1     = lag(ect),
                        d_brent    = d_brent,
                        d_usd      = d_usd,
                        d_oil_l1   = lag(d_oil),
                        d_brent_l1 = lag(d_brent),
                        d_usd_l1   = lag(d_usd))
  sr <- lm(d_oil ~ ., data = sr_data)

  list(lr = lr, sr = sr, ect = ect, n = length(oil),
       oil = oil, brent = brent, usd = usd)
}

# The three forecast equations of the doc, iterated for h = 1, ..., H:
#   d_oil_{T+h} = c + alpha ect_{T+h-1} + b0 d_brent_{T+h} + ... (short run)
#   oil_{T+h}   = oil_{T+h-1} + d_oil_{T+h}
#   ect_{T+h}   = oil_{T+h} - b0 - b1 brent_{T+h} - b2 usd_{T+h} - delta (T+h)
# brent_fc, usd_fc: h x N matrices of driver log levels for T+1, ..., T+h.
# shocks: h x N matrix of short-run shocks (zeros = point forecast).
ecm_paths <- function(fit, h, brent_fc, usd_fc, shocks = matrix(0, h, 1)) {
  b  <- coef(fit$sr)
  lr <- coef(fit$lr)
  n  <- fit$n
  N  <- ncol(shocks)

  # Values at the origin T, one per path
  oil_prev   <- rep(fit$oil[n], N)
  ect_prev   <- rep(fit$ect[n], N)
  doil_prev  <- rep(fit$oil[n] - fit$oil[n - 1], N)
  brent_prev <- rep(fit$brent[n], N)
  usd_prev   <- rep(fit$usd[n], N)
  dbr_prev   <- rep(fit$brent[n] - fit$brent[n - 1], N)
  dus_prev   <- rep(fit$usd[n] - fit$usd[n - 1], N)

  out <- matrix(NA_real_, h, N)
  for (j in 1:h) {
    dbr <- brent_fc[j, ] - brent_prev
    dus <- usd_fc[j, ] - usd_prev
    doil <- b[["(Intercept)"]] + b[["ect_l1"]] * ect_prev +
      b[["d_brent"]] * dbr + b[["d_usd"]] * dus +
      b[["d_oil_l1"]] * doil_prev +
      b[["d_brent_l1"]] * dbr_prev + b[["d_usd_l1"]] * dus_prev + shocks[j, ]
    oil_now <- oil_prev + doil
    ect_now <- oil_now - lr[["(Intercept)"]] - lr[["brent"]] * brent_fc[j, ] -
      lr[["usd"]] * usd_fc[j, ] - lr[["trend"]] * (n + j)
    out[j, ] <- oil_now

    # move one quarter forward
    oil_prev   <- oil_now
    ect_prev   <- ect_now
    doil_prev  <- doil
    dbr_prev   <- dbr
    dus_prev   <- dus
    brent_prev <- brent_fc[j, ]
    usd_prev   <- usd_fc[j, ]
  }
  out
}

# Random walk for a driver: the last observed log level, held for h quarters
random_walk <- function(x, h, N = 1) matrix(x[length(x)], h, N)

# Year-on-year inflation over the forecast horizon: forecast log level minus
# the level four quarters earlier (observed for h <= 4, forecast afterwards).
# y_hist: observed log levels up to T; y_fc: forecast log levels T+1..T+h.
yoy_forecast <- function(y_hist, y_fc) {
  y_all <- c(y_hist, drop(y_fc))
  n <- length(y_hist)
  h <- length(y_all) - n
  y_all[n + 1:h] - y_all[n + 1:h - 4]
}


# 5. Aggregation to headline CPI ---------------------------------------------

# The CPI is chained every December with that year's basket weights. In
# quarterly data we link at Q4 (the quarter that contains December):
#   P_cpi(t) = P_cpi(Q4 of previous year) *
#              sum_i w_i * P_i(t) / P_i(Q4 of previous year) / sum_i w_i
# Forecast quarters use one fixed weight vector (random walk on the weights:
# the last observed weights are held over the horizon).
#
# hist:     observed data up to the origin T (from load_quarterly)
# fc_dates: the h forecast dates
# fc_y:     named list (block_names) of h x N matrices of forecast log levels
# w:        named vector of block weights (same names as block_names)
# Returns an h x N matrix of forecast headline y-y inflation (%).
aggregate_headline <- function(hist, fc_dates, fc_y, w) {
  h <- length(fc_dates)
  N <- ncol(fc_y[[1]])

  # Forecast index levels of each block
  lev <- list()
  for (b in names(fc_y)) lev[[b]] <- exp(fc_y[[b]] / 100)

  # Observed index level of a block ("cpi" = headline) at a date
  hist_level <- function(block, date) {
    if (block == "cpi") col <- "cpi_total"
    else                col <- paste0("cpi_", block)
    hist[[col]][hist$date == date]
  }

  # Headline index level, quarter by quarter
  head_lev <- matrix(NA_real_, h, N)
  for (j in 1:h) {
    base_date <- as.Date(paste0(year(fc_dates[j]) - 1, "-10-01"))   # Q4 of previous year
    k <- match(base_date, fc_dates)                     # is the base in the forecast?
    if (is.na(k)) base_head <- hist_level("cpi", base_date)
    else          base_head <- head_lev[k, ]
    link <- 0
    for (b in block_names) {
      if (is.na(k)) base_b <- hist_level(b, base_date)
      else          base_b <- lev[[b]][k, ]
      link <- link + w[[b]] * lev[[b]][j, ] / base_b
    }
    head_lev[j, ] <- base_head * link / sum(w)
  }

  # y-y inflation: the level four quarters earlier is observed or forecast
  y_head <- log100(head_lev)
  pi <- matrix(NA_real_, h, N)
  for (j in 1:h) {
    lag_date <- seq(fc_dates[j], by = "-1 year", length.out = 2)[2]
    k <- match(lag_date, fc_dates)
    if (is.na(k)) y_lag <- log100(hist_level("cpi", lag_date))
    else          y_lag <- y_head[k, ]
    pi[j, ] <- y_head[j, ] - y_lag
  }
  pi
}


# 6. One full forecast from an origin ----------------------------------------

# Step 1: seasonal adjustment and estimation on `hist` (data up to the
# origin). X-13 on each block, then the ECM on adjusted oil products and an
# ARIMA on each other adjusted block.
# Returns, per block: sa (adjusted log level), sf_fc (seasonal component
# forecast for H quarters), and the fitted models (ecm, arima).
fit_blocks <- function(hist, H, specs) {
  adj <- list()
  for (b in block_names) {
    adj[[b]] <- x13_adjust(hist[[paste0("cpi_", b)]], min(hist$date), H)
  }
  ecm <- fit_ecm(adj$oil$sa, hist$y_brent, hist$y_usd)
  arima_fits <- list()
  for (b in c("rent", "imp_xoil", "dom_xrent")) {
    arima_fits[[b]] <- fit_arima(adj[[b]]$sa, specs[[b]], hist$date, hist)
  }
  list(adj = adj, ecm = ecm, arima = arima_fits)
}

# Step 2: forecast. Each block is forecast on the adjusted scale (random-walk
# Brent and USD/CHF for the ECM), the X-13 seasonal component is added back,
# and the four blocks are aggregated to headline y-y inflation for
# h = 1, ..., H. Used for the recursive evaluation (06) and the final
# forecast (05). `fits` can be passed to avoid estimating twice.
forecast_point <- function(hist, H, specs, fits = fit_blocks(hist, H, specs)) {
  fc_dates <- seq(max(hist$date), by = "quarter", length.out = H + 1)[-1]

  fc_y <- list()
  fc_y$oil <- ecm_paths(fits$ecm, H, random_walk(hist$y_brent, H),
                        random_walk(hist$y_usd, H)) + fits$adj$oil$sf_fc
  for (b in names(fits$arima)) {
    fc_y[[b]] <- arima_paths(fits$arima[[b]], fits$adj[[b]]$sa, H) + fits$adj[[b]]$sf_fc
  }
  fc_y <- fc_y[block_names]

  headline <- drop(aggregate_headline(hist, fc_dates, fc_y, latest_weights(hist)))
  list(dates = fc_dates, blocks = fc_y, fits = fits, headline = headline)
}


# 7. Evaluation helpers ------------------------------------------------------

# Wald test of R b = r with a HAC (Newey-West) covariance. Forecast errors
# at horizon h overlap, so they follow an MA(h-1): lag = h - 1.
# Returns the chi-squared statistic and its p-value.
wald_hac <- function(fit, R, r, h) {
  V <- sandwich::NeweyWest(fit, lag = h - 1, prewhite = FALSE, adjust = TRUE)
  diff <- R %*% coef(fit) - r
  stat <- unname(drop(t(diff) %*% solve(R %*% V %*% t(R)) %*% diff))
  c(stat = stat, p = pchisq(stat, df = nrow(R), lower.tail = FALSE))
}

# Weak efficiency (course, section 3.1.1 II): h-step errors should be at most
# MA(h-1). Fit an MA(h-1) to the errors and test that its residuals are white
# noise with a Ljung-Box test on `lags` lags (degrees of freedom corrected
# for the h-1 MA coefficients). For h = 1: Ljung-Box on the errors directly.
# Returns the Ljung-Box statistic and its p-value (NA if the MA cannot be
# estimated).
weak_efficiency <- function(e, h, lags = 4) {
  if (h == 1) {
    lb <- Box.test(e, lag = lags, type = "Ljung-Box")
  } else {
    # MA(h-1) by maximum likelihood; if it fails, by CSS; if that fails, NA
    fit <- tryCatch(arima(e, order = c(0, 0, h - 1)), error = function(err) NULL)
    if (is.null(fit)) {
      fit <- tryCatch(arima(e, order = c(0, 0, h - 1), method = "CSS"), error = function(err) NULL)
    }
    if (is.null(fit)) return(c(stat = NA_real_, p = NA_real_))
    lb <- Box.test(residuals(fit), lag = h - 1 + lags, type = "Ljung-Box", fitdf = h - 1)
  }
  c(stat = unname(lb$statistic), p = lb$p.value)
}

# Diebold-Mariano test of equal accuracy, with the Harvey-Leybourne-Newbold
# small-sample correction. e1 = model errors, e2 = benchmark errors.
# A negative statistic means the model is more accurate. Two-sided p-value.
dm_test <- function(e1, e2, h, loss = "squared") {
  if (loss == "squared") d <- e1^2 - e2^2          # loss differential
  else                   d <- abs(e1) - abs(e2)
  n    <- length(d)
  dbar <- mean(d)

  # autocovariance of d at lag k
  gamma <- function(k) sum((d[(k + 1):n] - dbar) * (d[1:(n - k)] - dbar)) / n

  # long-run variance with h-1 lags (Bartlett weights)
  terms <- numeric(h - 1)
  for (k in seq_len(h - 1)) terms[k] <- (1 - k / h) * gamma(k)
  lrv <- gamma(0) + 2 * sum(terms)

  stat <- dbar / sqrt(lrv / n) * sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
  c(stat = stat, p = 2 * pt(-abs(stat), df = n - 1))
}
