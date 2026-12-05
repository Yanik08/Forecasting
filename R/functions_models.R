# Model functions ------------------------------------------------------------
# Selection (03) and estimation of the block models: an ARIMA with dummies
# and an external driver for rents, imported goods excl. oil and domestic
# goods excl. rents, and an ECM for oil products. The model of each block is
# set in R/setup.R (arima_specs).


# Model selection (03) -------------------------------------------------------

# Regressors of a candidate model: the dummy columns of the block and the
# driver in the given form:
#   "none": no driver;
#   "lagL": the lagged levels x_l1, ..., x_lL (one coefficient each);
#   "sumK": the sum x_l1 + ... + x_lK (one coefficient).
# Returns NULL when there is no regressor.
make_xreg <- function(data, dummies, driver, form) {
  X <- as.matrix(data[, dummies, drop = FALSE])
  if (form != "none") {
    type <- substr(form, 1, 3)                   # "lag" or "sum"
    K    <- as.numeric(substring(form, 4))       # "lag2" -> 2, "sum4" -> 4
    lags <- as.matrix(data[, paste0(driver, "_l", 1:K)])
    if (type == "sum") lags <- cbind(driver_sum = rowSums(lags))
    X <- cbind(X, lags)
  }
  if (ncol(X) == 0) return(NULL)
  X
}

# ARIMA(p,1,q) with drift. The drift enters as a linear trend in levels
# (1, 2, ..., n), which after differencing is the constant mu of diff(y).
arima_drift <- function(y, p, q, X = NULL) {
  arima(y, order = c(p, 1, q), xreg = cbind(drift = 1:length(y), X))
}

# Model selection for one block: ARIMA(p,1,q) with drift, p = 0..max.p,
# q = 0..max.q, with the dummies of the block, for each form of the driver.
# For each model we compute AIC and BIC (k = number of coefficients + 1 for
# the variance of the shocks) and the Ljung-Box p-value of the residuals
# (8 lags = 2 years, H0 = no autocorrelation). One row per model.
select_arima <- function(y, data, dummies, driver, forms, max.p = 3, max.q = 2) {
  results <- NULL
  for (form in forms) {
    X <- make_xreg(data, dummies, driver, form)
    for (p in 0:max.p) {
      for (q in 0:max.q) {
        # suppressWarnings: the optimizer may try a negative variance on the
        # way (log(s2) warnings); the fitted values are not affected
        fit <- try(suppressWarnings(arima_drift(y, p, q, X)), silent = TRUE)
        if (inherits(fit, "try-error")) next          # skip models that fail

        loglik <- fit$loglik
        k <- length(fit$coef) + 1
        n <- fit$nobs
        aic <- -2 * loglik + 2 * k
        bic <- -2 * loglik + k * log(n)
        lb  <- ljung_box(residuals(fit), 8, fitdf = p + q)

        results <- rbind(results, data.frame(p = p, q = q, driver = form,
                                             aic = aic, bic = bic, lb_p = lb[["p"]]))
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

# ARIMA(p,1,q) with drift on the adjusted log level y, with the dummies and
# the driver of spec (an element of arima_specs in R/setup.R):
#   diff(y)_t = mu + delta' D_t + b_1 dx_{t-1} + ... + b_L dx_{t-L} + ARMA
#
# - Drift: the trend 1, 2, ..., n, i.e. the constant mu after differencing.
# - Dummies: D_t = 1 inside the period, 0 outside. They enter in levels as
#   cumsum(D), which arima() differences into D_t. A dummy whose period is not
#   in the sample (early origins in 05) is left out. D = 0 in the forecast.
# - Driver: its lagged levels x_{t-1}, ..., x_{t-L} (driver_lags = L), or
#   their sum (driver_sum = K, one coefficient on x_{t-1} - x_{t-1-K}).
#
# Estimation by maximum likelihood; if it fails (short samples in 05), by CSS.
# The dummies and the driver are stored in the fit for the forecast.
fit_arima <- function(y, spec, dates = NULL, data = NULL) {
  n <- length(y)
  xreg <- cbind(drift = 1:n)

  # Dummies
  dummy_growth <- NULL                       # n x k matrix of D_t
  for (name in names(spec$dummies)) {
    period <- spec$dummies[[name]]
    D <- as.numeric(dates >= as.Date(period[["from"]]) & dates <= as.Date(period[["to"]]))
    if (sum(D) == 0) next                    # period not in the sample
    xreg <- cbind(xreg, cumsum(D))
    colnames(xreg)[ncol(xreg)] <- name
    dummy_growth <- cbind(dummy_growth, D)
    colnames(dummy_growth)[ncol(dummy_growth)] <- name
  }

  # Driver: lagged levels (or their sum), named driver_l1, driver_l2, ...
  driver_levels <- NULL
  if (!is.null(spec$driver)) {
    summed <- !is.null(spec$driver_sum)
    if (summed) K <- spec$driver_sum
    else        K <- spec$driver_lags
    driver_levels <- as.matrix(data[, paste0(spec$driver, "_l", 1:K)])
    if (summed) driver_levels <- cbind(rowSums(driver_levels))
    colnames(driver_levels) <- paste0("driver_l", 1:ncol(driver_levels))
    xreg <- cbind(xreg, driver_levels)
  }

  # do.call() writes the data itself into fit$call, which predict() needs
  # in the check of 04
  args <- list(x = y, order = spec$order, xreg = xreg)
  fit  <- try(do.call(arima, args), silent = TRUE)
  if (inherits(fit, "try-error")) fit <- do.call(arima, c(args, method = "CSS"))

  # Kept for the forecast
  fit$dummy_growth  <- dummy_growth
  fit$driver_levels <- driver_levels
  if (!is.null(spec$driver)) {
    fit$driver_x   <- data[[spec$driver]]          # driver level at t = 1..n
    fit$driver_K   <- K
    fit$driver_sum <- summed
    fit$driver_path <- if (is.null(spec$driver_path)) "level" else spec$driver_path
  }
  fit
}

# Coefficients of a fitted ARIMA in our notation:
#   x_t = a_1 x_{t-1} + ... + a_p x_{t-p} + e_t + m_1 e_{t-1} + ... + m_q e_{t-q}
#   with x_t = diff(y)_t - mu - delta' D_t - beta' (change in the driver lags)
arima_coefs <- function(fit) {
  cf <- coef(fit)
  p  <- fit$arma[1]                          # number of AR terms
  q  <- fit$arma[2]                          # number of MA terms

  a <- numeric(0); m <- numeric(0); delta <- numeric(0); beta <- numeric(0)
  if (p > 0) a <- cf[paste0("ar", 1:p)]
  if (q > 0) m <- cf[paste0("ma", 1:q)]
  if (!is.null(fit$dummy_growth))  delta <- cf[colnames(fit$dummy_growth)]
  if (!is.null(fit$driver_levels)) beta  <- cf[colnames(fit$driver_levels)]

  list(a = unname(a), m = unname(m), mu = unname(cf["drift"]),
       delta = unname(delta), beta = unname(beta))
}

# Lagged levels of the driver for the h quarters after the sample:
# x_{T+j-k} is observed if T+j-k <= T; afterwards it is held at its last
# value x_T ("level") or grows from x_T at its average change g ("mean").
# Returns an h x K matrix (h x 1 if the lags are summed).
driver_future <- function(fit, h) {
  x <- fit$driver_x
  n <- length(x)
  K <- fit$driver_K
  g <- 0
  if (fit$driver_path == "mean") g <- mean(diff(x), na.rm = TRUE)

  out <- matrix(NA, h, K)
  for (j in 1:h) {
    for (k in 1:K) {
      t <- n + j - k                         # quarter of x_{T+j-k}
      if (t <= n) out[j, k] <- x[t]                    # observed
      else        out[j, k] <- x[n] + g * (t - n)      # future
    }
  }
  if (fit$driver_sum) out <- cbind(rowSums(out))
  colnames(out) <- colnames(fit$driver_levels)
  out
}

# Regressors after the sample in the form predict() needs (only for the
# check in 04): the drift continues (n + 1, ..., n + h), each cumulated
# dummy stays at its last value (D = 0), the driver from driver_future().
arima_newxreg <- function(fit, n, h) {
  out <- cbind(drift = n + 1:h)
  D <- fit$dummy_growth
  if (!is.null(D)) {
    for (j in 1:ncol(D)) {
      out <- cbind(out, rep(sum(D[, j]), h))
      colnames(out)[ncol(out)] <- colnames(D)[j]
    }
  }
  if (!is.null(fit$driver_levels)) out <- cbind(out, driver_future(fit, h))
  out
}


# Oil ECM -------------------------------------------------------------------

# Engle-Granger two-step estimation.
# Step 1, long run:  oil_t = b0 + b1 brent_t + b2 usd_t + zeta t + ect_t
# Step 2, short run: d_oil_t = c + alpha ect_{t-1} + l_b d_brent_t + l_s d_usd_t
#                    + phi d_oil_{t-1} + l_b1 d_brent_{t-1} + l_s1 d_usd_{t-1} + e_t
fit_ecm <- function(oil, brent, usd) {
  trend <- 1:length(oil)
  lr  <- lm(oil ~ brent + usd + trend)
  ect <- unname(residuals(lr))

  d_oil   <- c(NA, diff(oil))
  d_brent <- c(NA, diff(brent))
  d_usd   <- c(NA, diff(usd))
  sr_data <- data.frame(d_oil      = d_oil,
                        ect_l1     = lag_k(ect),
                        d_brent    = d_brent,
                        d_usd      = d_usd,
                        d_oil_l1   = lag_k(d_oil),
                        d_brent_l1 = lag_k(d_brent),
                        d_usd_l1   = lag_k(d_usd))
  sr <- lm(d_oil ~ ect_l1 + d_brent + d_usd + d_oil_l1 + d_brent_l1 + d_usd_l1, data = sr_data)

  list(lr = lr, sr = sr, ect = ect, n = length(oil), oil = oil, brent = brent, usd = usd)
}
