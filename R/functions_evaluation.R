# Evaluation functions -------------------------------------------------------
# Tests written by hand: the tests of the out-of-sample forecast errors
# (scripts/05_evaluation.qmd, course chapter 3), and the Ljung-Box test, also
# used on the model residuals in 03 and 04.

# Newey-West (HAC) covariance matrix of the coefficients of a regression
# (course, appendix A.1.6). Forecast errors at horizon h overlap, so they are
# autocorrelated up to lag h - 1; the usual OLS standard errors would be wrong.
#   V = (X'X)^-1  S  (X'X)^-1  *  n / (n - k)
#   S = sum_t u_t^2 x_t x_t'                                      (lag 0)
#     + sum_{j=1..lag} w_j sum_t u_t u_{t-j} (x_t x_{t-j}' + x_{t-j} x_t')
#   w_j = 1 - j / (lag + 1)   (Bartlett weights: less weight on far lags)
# x_t = regressors of observation t, u_t = its residual, n observations,
# k coefficients; n / (n - k) is the small-sample correction.
newey_west <- function(fit, lag) {
  X  <- model.matrix(fit)           # regressors, one row per observation
  u  <- residuals(fit)
  n  <- nrow(X)
  k  <- ncol(X)
  Xu <- X * u                       # row t = u_t * x_t

  S <- t(Xu) %*% Xu                 # lag 0
  for (j in seq_len(lag)) {         # lags 1 to `lag`
    w <- 1 - j / (lag + 1)
    G <- t(Xu[(j + 1):n, , drop = FALSE]) %*% Xu[1:(n - j), , drop = FALSE]
    S <- S + w * (G + t(G))
  }

  XtX_inv <- solve(t(X) %*% X)
  XtX_inv %*% S %*% XtX_inv * n / (n - k)
}

# Wald test of R b = r with the Newey-West covariance, lag = h - 1.
# Returns the chi-squared statistic and its p-value.
wald_hac <- function(fit, R, r, h) {
  V <- newey_west(fit, lag = h - 1)
  diff <- R %*% coef(fit) - r
  stat <- unname(drop(t(diff) %*% solve(R %*% V %*% t(R)) %*% diff))
  c(stat = stat, p = pchisq(stat, df = nrow(R), lower.tail = FALSE))
}

# Ljung-Box test of white noise (course, section 2.2.1, equation 21):
#   Q = T (T + 2) sum_{k=1..m} rho_k^2 / (T - k)  ~  chi2(m - fitdf)
# rho_k = sample autocorrelation of x at lag k, m = number of lags. fitdf =
# number of estimated ARMA coefficients when x are residuals of a model
# (they use up degrees of freedom). H0 = no autocorrelation up to lag m.
ljung_box <- function(x, m, fitdf = 0) {
  n   <- length(x)
  dev <- x - mean(x)
  rho <- numeric(m)
  for (k in 1:m) rho[k] <- sum(dev[(k + 1):n] * dev[1:(n - k)]) / sum(dev^2)
  Q <- n * (n + 2) * sum(rho^2 / (n - 1:m))
  c(stat = Q, p = pchisq(Q, df = m - fitdf, lower.tail = FALSE))
}

# Weak efficiency (course, section 3.1.1 II): h-step errors should be at most
# MA(h-1). Fit an MA(h-1) to the errors and test that its residuals are white
# noise with a Ljung-Box test on `lags` lags (degrees of freedom corrected
# for the h-1 MA coefficients). For h = 1: Ljung-Box on the errors directly.
# Returns the Ljung-Box statistic and its p-value (NA if the MA cannot be
# estimated).
weak_efficiency <- function(e, h, lags = 4) {
  if (h == 1) {
    lb <- ljung_box(e, lags)
  } else {
    # MA(h-1) by maximum likelihood; if it fails, by CSS; if that fails, NA
    fit <- tryCatch(arima(e, order = c(0, 0, h - 1)), error = function(err) NULL)
    if (is.null(fit)) {
      fit <- tryCatch(arima(e, order = c(0, 0, h - 1), method = "CSS"), error = function(err) NULL)
    }
    if (is.null(fit)) return(c(stat = NA_real_, p = NA_real_))
    lb <- ljung_box(residuals(fit), h - 1 + lags, fitdf = h - 1)
  }
  lb
}

# Diebold-Mariano test of equal accuracy (course, section 3.1.2 IV.2).
# e1 = model errors, e2 = benchmark errors. DM = mean(d) / sqrt(lrv / n) is
# N(0,1) under H0: E(d) = 0. A negative statistic means the model is more
# accurate. Two-sided p-value.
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

  stat <- dbar / sqrt(lrv / n)
  c(stat = stat, p = 2 * pnorm(-abs(stat)))
}
