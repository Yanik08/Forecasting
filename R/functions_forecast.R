# Forecast functions ---------------------------------------------------------
# Point forecasts of each block and their aggregation to headline CPI.
# Used by 04, 05 and 06.
#   T = last observed quarter (the forecast origin), h = 1, ..., H.


# ARIMA blocks ---------------------------------------------------------------

# Optimal h-step forecast of an ARIMA(p,1,q) with drift, dummies and driver,
# fitted by fit_arima() on the adjusted log level y.
#   1. x = observed inflation minus drift, dummy effects and driver
#      contribution: the ARMA part.
#   2. Iterate the ARMA equation forward, with future shocks = 0 (their
#      expectation) and past values and residuals as observed.
#   3. Add back the drift and the future driver contribution (D = 0 in the
#      forecast), and cumulate inflation to log levels.
# Returns the forecast log levels y_{T+1}, ..., y_{T+h}.
arima_forecast <- function(fit, y, h) {
  cf <- arima_coefs(fit)
  n  <- length(y)
  p  <- length(cf$a)
  q  <- length(cf$m)

  # Effect of the dummies on observed inflation: delta inside each period
  dummy_effect <- rep(0, n - 1)
  if (!is.null(fit$dummy_growth)) {
    dummy_effect <- drop(fit$dummy_growth[-1, , drop = FALSE] %*% cf$delta)
  }

  # Contribution of the driver: beta' (change in the lagged levels), observed
  # in the sample and from driver_future() over the horizon
  driver_hist <- rep(0, n - 1)
  driver_fut  <- rep(0, h)
  if (!is.null(fit$driver_levels)) {
    levels  <- rbind(fit$driver_levels, driver_future(fit, h))   # n + h rows
    contrib <- drop(diff(levels) %*% cf$beta)                     # n + h - 1 values
    driver_hist <- contrib[1:(n - 1)]
    driver_fut  <- contrib[n - 1 + 1:h]
  }

  # 1. Observed ARMA part and residuals, then h zeros for the future
  x <- diff(y) - cf$mu - dummy_effect - driver_hist
  e <- as.numeric(residuals(fit))[-1]
  m <- length(x)                                 # number of observed values
  x <- c(x, rep(0, h))
  e <- c(e, rep(0, h))                           # future shocks = 0

  # 2. ARMA recursion
  for (j in 1:h) {
    t  <- m + j
    ar <- 0
    ma <- 0
    for (i in seq_len(p)) ar <- ar + cf$a[i] * x[t - i]
    for (i in seq_len(q)) ma <- ma + cf$m[i] * e[t - i]
    x[t] <- ar + ma
  }

  # 3. Forecast q-o-q inflation, cumulated from the last observed level
  dy <- x[m + 1:h] + cf$mu + driver_fut
  y[n] + cumsum(dy)
}


# Oil ECM -------------------------------------------------------------------

# The three equations, iterated for j = 1, ..., h:
#   d_oil_{T+j} = c + alpha ect_{T+j-1} + l_b d_brent_{T+j} + l_s d_usd_{T+j}
#                 + phi d_oil_{T+j-1} + l_b1 d_brent_{T+j-1} + l_s1 d_usd_{T+j-1}
#   oil_{T+j}   = oil_{T+j-1} + d_oil_{T+j}
#   ect_{T+j}   = oil_{T+j} - b0 - b1 brent_{T+j} - b2 usd_{T+j} - zeta (T+j)
# brent_fc, usd_fc: log levels of Brent and CHF/USD for T+1, ..., T+h.
# Returns the forecast log levels of oil products.
ecm_forecast <- function(fit, h, brent_fc, usd_fc) {
  b  <- coef(fit$sr)                             # short run
  lr <- coef(fit$lr)                             # long run
  n  <- fit$n

  # Values at the origin T
  oil_prev   <- fit$oil[n]
  ect_prev   <- fit$ect[n]
  doil_prev  <- fit$oil[n]   - fit$oil[n - 1]
  brent_prev <- fit$brent[n]
  usd_prev   <- fit$usd[n]
  dbr_prev   <- fit$brent[n] - fit$brent[n - 1]
  dus_prev   <- fit$usd[n]   - fit$usd[n - 1]

  out <- numeric(h)
  for (j in 1:h) {
    dbr  <- brent_fc[j] - brent_prev
    dus  <- usd_fc[j] - usd_prev
    doil <- b[["(Intercept)"]] + b[["ect_l1"]] * ect_prev +
            b[["d_brent"]] * dbr + b[["d_usd"]] * dus +
            b[["d_oil_l1"]] * doil_prev + b[["d_brent_l1"]] * dbr_prev + b[["d_usd_l1"]] * dus_prev
    oil_now <- oil_prev + doil
    ect_now <- oil_now - lr[["(Intercept)"]] - lr[["brent"]] * brent_fc[j] -
               lr[["usd"]] * usd_fc[j] - lr[["trend"]] * (n + j)
    out[j] <- oil_now

    # move one quarter forward
    oil_prev   <- oil_now
    ect_prev   <- ect_now
    doil_prev  <- doil
    dbr_prev   <- dbr
    dus_prev   <- dus
    brent_prev <- brent_fc[j]
    usd_prev   <- usd_fc[j]
  }
  out
}

# Random walk: the last observed value, held for h quarters
random_walk <- function(x, h) rep(x[length(x)], h)

# Year-on-year inflation over the horizon: forecast log level minus the
# level four quarters earlier (observed for h <= 4, forecast afterwards).
yoy_forecast <- function(y_hist, y_fc) {
  y_all <- c(y_hist, y_fc)
  n <- length(y_hist)
  h <- length(y_fc)
  out <- numeric(h)
  for (j in 1:h) out[j] <- y_all[n + j] - y_all[n + j - 4]
  out
}


# Aggregation to headline CPI -----------------------------------------------

# The CPI is chained every December with that year's weights. In quarterly
# data we link at Q4 (the quarter that contains December):
#   P_cpi(t) = P_cpi(Q4) * sum_i w_i P_i(t) / P_i(Q4) / sum_i w_i
# where Q4 is the fourth quarter of the previous year. The weights w are held
# fixed over the horizon (random walk on the weights).
#   hist:     observed data up to the origin (from load_quarterly)
#   fc_dates: the h forecast dates
#   fc_y:     list of forecast log levels, one element per block
# Returns forecast headline y-y inflation (%).
aggregate_headline <- function(hist, fc_dates, fc_y, w) {
  h <- length(fc_dates)

  # Index levels, observed and forecast, for headline and each block
  dates <- c(hist$date, fc_dates)
  level <- list(cpi = c(hist$cpi_total, rep(NA, h)))
  for (b in block_names) level[[b]] <- c(hist[[paste0("cpi_", b)]], exp(fc_y[[b]] / 100))

  # Headline level of each forecast quarter, in date order, so that a Q4
  # used as base later is already computed
  n <- nrow(hist)
  for (j in 1:h) {
    t    <- n + j
    base <- which(dates == as.Date(paste0(year_of(dates[t]) - 1, "-10-01")))  # Q4 of last year
    link <- 0
    for (b in block_names) link <- link + w[[b]] * level[[b]][t] / level[[b]][base]
    level$cpi[t] <- level$cpi[base] * link / sum(w)
  }

  # y-y inflation: compared with the level four quarters earlier
  y <- log100(level$cpi)
  y[n + 1:h] - y[n + 1:h - 4]
}


# One full forecast from an origin ------------------------------------------

# Step 1: X-13 on each block, then the ECM on adjusted oil products and an
# ARIMA on each other adjusted block, all on `hist` (data up to the origin).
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

# Step 2: forecast each block on the adjusted scale (random-walk Brent and
# CHF/USD for the ECM), add the X-13 seasonal component back, and aggregate
# to headline y-y inflation for h = 1, ..., H. Used by 05 and 06.
forecast_point <- function(hist, H, specs) {
  fits <- fit_blocks(hist, H, specs)
  fc_dates <- seq(max(hist$date), by = "quarter", length.out = H + 1)[-1]

  fc_y <- list()
  fc_y$oil <- ecm_forecast(fits$ecm, H, random_walk(hist$y_brent, H),
                           random_walk(hist$y_usd, H)) + fits$adj$oil$sf_fc
  for (b in c("rent", "imp_xoil", "dom_xrent")) {
    fc_y[[b]] <- arima_forecast(fits$arima[[b]], fits$adj[[b]]$sa, H) + fits$adj[[b]]$sf_fc
  }

  headline <- aggregate_headline(hist, fc_dates, fc_y, latest_weights(hist))
  list(dates = fc_dates, blocks = fc_y, fits = fits, headline = headline)
}
