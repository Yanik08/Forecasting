# Evaluation functions -------------------------------------------------------
# Tests written by hand: residual tests (03, 04) and tests of the
# out-of-sample forecast errors (05).


# Residual tests -------------------------------------------------------------

# Ljung-Box test of white noise:
#   Q = T (T + 2) sum_{k=1..m} rho_k^2 / (T - k)  ~  chi2(m - fitdf)
# rho_k = sample autocorrelation at lag k, m = number of lags, fitdf =
# number of estimated ARMA coefficients when x are residuals of a model.
# H0 = no autocorrelation up to lag m.
ljung_box <- function(x, m, fitdf = 0) {
  n   <- length(x)
  dev <- x - mean(x)
  rho <- numeric(m)
  for (k in 1:m) rho[k] <- sum(dev[(k + 1):n] * dev[1:(n - k)]) / sum(dev^2)
  Q <- n * (n + 2) * sum(rho^2 / (n - 1:m))
  c(stat = Q, p = pchisq(Q, df = m - fitdf, lower.tail = FALSE))
}

# Jarque-Bera test of normality:
#   JB = n (S^2 / 6 + (K - 3)^2 / 24)  ~  chi2(2)
# S = skewness, K = kurtosis. H0 = normal (S = 0, K = 3).
jarque_bera <- function(x) {
  n   <- length(x)
  dev <- x - mean(x)
  S <- mean(dev^3) / mean(dev^2)^1.5
  K <- mean(dev^4) / mean(dev^2)^2
  JB <- n * (S^2 / 6 + (K - 3)^2 / 24)
  c(stat = JB, p = pchisq(JB, df = 2, lower.tail = FALSE), skewness = S, kurtosis = K)
}

# Granger causality: do L lags of x help predict y, given L lags of y?
#   unrestricted: y_t = c + sum a_i y_{t-i} + sum b_i x_{t-i} + u_t
#   restricted:   y_t = c + sum a_i y_{t-i} + u_t
#   F = ((RSS_r - RSS_u) / L) / (RSS_u / (n - 2L - 1)),  H0: b_1 = ... = b_L = 0
granger_test <- function(y, x, L) {
  n <- length(y)
  rows <- (L + 1):n                          # observations with all lags
  Y  <- y[rows]
  Ly <- matrix(NA, length(rows), L)
  Lx <- matrix(NA, length(rows), L)
  for (i in 1:L) {
    Ly[, i] <- y[rows - i]
    Lx[, i] <- x[rows - i]
  }
  rss_u <- sum(residuals(lm(Y ~ Ly + Lx))^2)
  rss_r <- sum(residuals(lm(Y ~ Ly))^2)
  df    <- length(Y) - 2 * L - 1
  F <- ((rss_r - rss_u) / L) / (rss_u / df)
  c(stat = F, p = pf(F, L, df, lower.tail = FALSE))
}


# Tests of the forecast errors (05) -----------------------------------------

# Newey-West (HAC) covariance matrix of the coefficients of a regression.
# Errors at horizon h overlap, so they are autocorrelated up to lag h - 1
# and the usual OLS standard errors would be wrong.
#   V = (X'X)^-1 S (X'X)^-1 * n / (n - k)
#   S = sum_t u_t^2 x_t x_t'                                     (lag 0)
#     + sum_{j=1..lag} w_j sum_t u_t u_{t-j} (x_t x_{t-j}' + x_{t-j} x_t')
#   w_j = 1 - j / (lag + 1)   (Bartlett weights: less weight on far lags)
newey_west <- function(fit, lag) {
  X <- model.matrix(fit)                     # regressors, one row per observation
  u <- residuals(fit)
  n <- nrow(X)
  k <- ncol(X)

  S <- matrix(0, k, k)
  for (t in 1:n) S <- S + u[t]^2 * X[t, ] %*% t(X[t, ])            # lag 0
  for (j in seq_len(lag)) {
    w <- 1 - j / (lag + 1)
    for (t in (j + 1):n) {
      cross <- u[t] * u[t - j] * X[t, ] %*% t(X[t - j, ])
      S <- S + w * (cross + t(cross))
    }
  }

  XtX_inv <- solve(t(X) %*% X)
  XtX_inv %*% S %*% XtX_inv * n / (n - k)
}

# Wald test of R b = r with the Newey-West covariance, lag = h - 1:
#   W = (R b - r)' (R V R')^-1 (R b - r)  ~  chi2(number of restrictions)
wald_hac <- function(fit, R, r, h) {
  V    <- newey_west(fit, lag = h - 1)
  diff <- R %*% coef(fit) - r
  stat <- drop(t(diff) %*% solve(R %*% V %*% t(R)) %*% diff)
  c(stat = stat, p = pchisq(stat, df = nrow(R), lower.tail = FALSE))
}

# Weak efficiency: h-step errors should be at most MA(h-1). We fit an
# MA(h-1) to the errors and test that its residuals are white noise
# (Ljung-Box, `lags` lags, degrees of freedom corrected for the h-1 MA
# coefficients). For h = 1: Ljung-Box on the errors themselves.
weak_efficiency <- function(e, h, lags = 4) {
  if (h == 1) return(ljung_box(e, lags))

  # MA(h-1) by maximum likelihood; if it fails, by CSS; if that fails, NA
  fit <- try(arima(e, order = c(0, 0, h - 1)), silent = TRUE)
  if (inherits(fit, "try-error")) fit <- try(arima(e, order = c(0, 0, h - 1), method = "CSS"), silent = TRUE)
  if (inherits(fit, "try-error")) return(c(stat = NA, p = NA))
  ljung_box(residuals(fit), h - 1 + lags, fitdf = h - 1)
}

# Diebold-Mariano test of equal accuracy. e1 = our errors, e2 = benchmark
# errors, d_t = loss(e1_t) - loss(e2_t).
#   DM = mean(d) / sqrt(lrv / n)  ~  N(0, 1) under H0: E(d) = 0
#   lrv = gamma_0 + 2 sum_{k=1..h-1} (1 - k/h) gamma_k   (long-run variance)
# Negative DM = our model more accurate. Two-sided p-value.
dm_test <- function(e1, e2, h, loss = "squared") {
  if (loss == "squared") d <- e1^2 - e2^2
  else                   d <- abs(e1) - abs(e2)
  n    <- length(d)
  dbar <- mean(d)

  # autocovariance of d at lag k
  gamma <- numeric(h)                         # gamma[k + 1] = gamma_k
  for (k in 0:(h - 1)) gamma[k + 1] <- sum((d[(k + 1):n] - dbar) * (d[1:(n - k)] - dbar)) / n

  lrv <- gamma[1]
  for (k in seq_len(h - 1)) lrv <- lrv + 2 * (1 - k / h) * gamma[k + 1]

  stat <- dbar / sqrt(lrv / n)
  c(stat = stat, p = 2 * pnorm(-abs(stat)))
}
