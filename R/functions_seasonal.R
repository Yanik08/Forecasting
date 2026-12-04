# Seasonality functions ------------------------------------------------------
# Used by scripts/03_descriptive_analysis.R (test) and by fit_blocks()
# (X-13 adjustment of every block before estimation).

# Seasonality test for one block on one sample: regress q-o-q inflation on
# quarter dummies; F-test H0 = "all quarters have the same mean inflation"
seasonal_test <- function(data) {
  fit <- lm(qoq ~ factor(quarter(date)), data = data)
  f   <- summary(fit)$fstatistic
  p   <- pf(f[["value"]], f[["numdf"]], f[["dendf"]], lower.tail = FALSE)
  tibble(f_stat  = round(f[["value"]], 2),
         p_value = round(p, 4),
         r2      = round(summary(fit)$r.squared, 2))
}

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
