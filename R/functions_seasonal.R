# Seasonality functions ------------------------------------------------------
# Used by 03 (test) and by fit_blocks() (X-13 adjustment of every block).

# Seasonality test: regress q-o-q inflation on quarter dummies (Q1 is the
# reference) and test that all quarters have the same mean inflation.
#   qoq_t = c + g2 Q2_t + g3 Q3_t + g4 Q4_t + u_t,   H0: g2 = g3 = g4 = 0
#   F = (R2 / 3) / ((1 - R2) / (n - 4))  ~  F(3, n - 4)
seasonal_test <- function(date, qoq) {
  quarter <- quarter_of(date)
  q2 <- as.numeric(quarter == 2)
  q3 <- as.numeric(quarter == 3)
  q4 <- as.numeric(quarter == 4)
  fit <- lm(qoq ~ q2 + q3 + q4)

  n  <- length(qoq)
  r2 <- summary(fit)$r.squared
  f_stat  <- (r2 / 3) / ((1 - r2) / (n - 4))
  p_value <- pf(f_stat, 3, n - 4, lower.tail = FALSE)
  data.frame(f_stat = round(f_stat, 2), p_value = round(p_value, 4), r2 = round(r2, 2))
}

# X-13ARIMA-SEATS on one quarterly price index (seasonal package). We impose
# the log transformation and keep the other defaults: automatic ARIMA model,
# automatic outlier detection, SEATS decomposition. X-13 also forecasts the
# seasonal factors h quarters ahead (seats.appendfcst).
# Returned on the log x 100 scale:
#   sa:    seasonally adjusted series = 100 * log(index) - seasonal component
#   sf_fc: seasonal component for the next h quarters (zero if X-13 finds no
#          seasonality, as for rents)
x13_adjust <- function(index, start_date, h) {
  series <- ts(index, start = c(year_of(start_date), quarter_of(start_date)), frequency = 4)
  model  <- suppressMessages(seasonal::seas(series, transform.function = "log",
                                            seats.appendfcst = "yes", forecast.maxlead = h,
                                            seats.save = "s10"))
  factors <- suppressMessages(seasonal::series(model, "s10"))   # NULL if not seasonal

  n <- length(index)
  if (is.null(factors)) seasonal <- rep(0, n + h)
  else                  seasonal <- 100 * log(as.numeric(factors))[1:(n + h)]

  list(model = model,
       sa    = log100(index) - seasonal[1:n],
       sf_fc = seasonal[n + 1:h])
}
