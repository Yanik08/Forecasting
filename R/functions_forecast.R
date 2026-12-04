# Forecast functions ---------------------------------------------------------
# Point forecasts of each block, written as loops (no forecast package), and
# their aggregation to headline CPI. Used by scripts/04_model_estimation.R,
# 05_evaluation.R and 06_forecasting.R.
#
# All forecast functions return a matrix with one row per horizon and one
# column per path. With zero shocks and one column we get the point forecast
# (the optimal forecast derived in the doc).
#   T = last observed quarter (the forecast origin), h = 1, ..., H.


# ARIMA blocks ---------------------------------------------------------------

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


# Oil ECM -------------------------------------------------------------------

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


# Aggregation to headline CPI -----------------------------------------------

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


# One full forecast from an origin ------------------------------------------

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
# h = 1, ..., H. Used for the recursive evaluation (05) and the final
# forecast (06). `fits` can be passed to avoid estimating twice.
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
