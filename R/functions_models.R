# Model functions ------------------------------------------------------------
# Selection (scripts/03_descriptive_analysis.R) and estimation of the block
# models: an ARIMA with dummies and an external driver for rents, imported
# goods excl. oil and domestic goods excl. rents, and an ECM for oil products.
# The model of each block is set in R/setup.R (arima_specs).


# Model selection (03) -------------------------------------------------------

# Quarterly time series starting in 2000Q1 (the estimation sample)
to_ts <- function(x) ts(x, start = c(2000, 1), frequency = 4)

# Regressors of a model: the dummy columns and the driver in the given form
# ("none", "lagL" or "sumK", see 03, section 5). Returns NULL when there are
# no regressors.
make_xreg <- function(data, dummies, driver, form) {
  X <- as.matrix(data[, dummies])
  if (form != "none") {
    k <- as.numeric(substr(form, 4, 4))                   # "lag2" -> 2, "sum4" -> 4
    lags <- as.matrix(data[, paste0(driver, "_l", 1:k)])  # x_l1, ..., x_lk
    if (substr(form, 1, 3) == "sum") lags <- cbind(driver_sum = rowSums(lags))
    X <- cbind(X, lags)
  }
  if (ncol(X) == 0) return(NULL)
  X
}

# ARIMA(p,1,q) with drift, estimated with arima(). The drift enters as a
# linear trend in levels (1, 2, ..., n), next to the regressors X (dummies,
# driver); after differencing it is the constant mu of diff(y).
arima_drift <- function(y, p, q, X = NULL) {
  arima(y, order = c(p, 1, q), xreg = cbind(drift = seq_along(y), X))
}

# Candidates: ARIMA(p,1,q) with drift, p = 0..3, q = 0..2 (12 models), with
# the dummies of each block, for each form of the driver. BIC chooses the
# orders and the driver form together, all on the same sample. No seasonal
# term: the series are seasonally adjusted.
# Ljung-Box on residuals, 8 lags (2 years): H0 = no autocorrelation.
#   data:         estimation sample (one column per variable)
#   vars:         adjusted log level of each block, e.g. c(rent = "sa_rent")
#   dummies_list: dummy columns of each block
#   drivers:      driver of each block; forms: candidate forms of each block
#   labels:       block names used in the results
select_models <- function(data, vars, dummies_list, drivers, forms, labels) {
  results <- tibble()
  for (b in names(vars)) {
    y <- to_ts(data[[vars[[b]]]])
    for (form in forms[[b]]) {
      X <- make_xreg(data, dummies_list[[b]], drivers[[b]], form)
      for (p in 0:3) {
        for (q in 0:2) {
          # suppressWarnings: the optimizer may try a negative variance on the
          # way (log(s2) warnings); the fitted values are not affected
          fit <- tryCatch(suppressWarnings(arima_drift(y, p, q, X)),
                          error = function(e) NULL)
          if (is.null(fit)) next                         # skip models that fail
          lb <- ljung_box(residuals(fit), 8, fitdf = p + q)
          results <- bind_rows(results, tibble(block = labels[[b]], p = p, q = q,
                                               driver = form, aic = fit$aic,
                                               bic = BIC(fit), lb_p = lb[["p"]]))
        }
      }
    }
  }
  results
}

# ECM formula with L lags, e.g. L = 1:
#   d_oil ~ ect_l1 + d_brent + d_usd + d_oil_l1 + d_brent_l1 + d_usd_l1
ecm_formula <- function(L) {
  terms <- "d_oil ~ ect_l1 + d_brent + d_usd"
  for (i in seq_len(L)) {
    terms <- paste0(terms, " + d_oil_l", i, " + d_brent_l", i, " + d_usd_l", i)
  }
  as.formula(terms)
}


# ARIMA blocks --------------------------------------------------------------

# ARIMA(p,1,q) with drift, on the seasonally adjusted log level y.
# The drift enters as a linear trend in levels (xreg = 1, 2, ..., n), which
# after differencing is the constant mu of the doc: (diff(y) - mu) is ARMA.
#
# Dummies (optional): spec$dummies = list(name = c(from, to), ...).
# Each dummy shifts mean growth by delta during its period. It enters in
# levels as the cumulated dummy, so that after differencing it is D_t = 1
# inside the period and 0 outside:
#   diff(y)_t = mu + sum_k delta_k * D_kt + ARMA.
# Two uses (see arima_specs in R/setup.R):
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

  # Dummies: one column per dummy, named as in arima_specs (R/setup.R)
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


# Oil ECM -------------------------------------------------------------------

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
