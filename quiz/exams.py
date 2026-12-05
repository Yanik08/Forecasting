# Mock exams in the format of the oral (Mock Exam 2026, V. Gradoux): one of our
# functions, questions a)-e) for 15 minutes, with small calculations.
#   E(section, title, intro, file, start, end, plus, [(question, answer), ...])
# The code excerpt is found as in questions.py. Numbers marked "hypothetical"
# are invented for the calculation; all others come from our results.

EXAMS = []


def E(sec, title, intro, file, start, end, plus, parts):
    EXAMS.append(dict(sec=sec, title=title, intro=intro, file=file, start=start, end=end,
                      plus=plus, parts=parts))


# ---------------------------------------------------------------------------
E("Model selection", "select_arima(): the ARIMA grid",
  "Consider our function that selects the ARIMA model of each block (R/functions_models.R), called in 03, section 5.",
  "R/functions_models.R", "select_arima <- function", 'aic = aic, bic = bic, lb_p = lb[["p"]]))', 4, [
  (r"""<p>Explain the objective of this function and the role of the three nested loops (over <code>form</code>, <code>p</code> and <code>q</code>).</p>""",
   r"""<p>It estimates every candidate model of each ARIMA block and stores its information criteria and residual test, so that we can choose the model in 03. It is called once per block (03). For each form of the external driver (<code>form</code>: "none", "lag1", "sum4", ...), <code>make_xreg()</code> builds the regressors, and the loops over \(p = 0..3\) and \(q = 0..2\) fit an ARIMA(p,1,q) with drift and the block's dummies (<code>arima_drift()</code>). Each row of <code>results</code> has p, q, driver form, AIC, BIC and the Ljung-Box p-value. BIC then chooses the orders and the driver form jointly, all on the same sample.</p>"""),
  (r"""<p>In 03 the candidate forms are: rents 4 ("none", "lag1", "lag2", "lag4"), imported goods 2 ("none", "lag1"), domestic goods 5 ("none", "lag1", "lag4", "sum2", "sum4"). How many models does <code>select_arima()</code> fit for each block? How many in 03 in total, knowing it is called twice per block (with and without the outlier dummies)?</p>""",
   r"""<p>Per form: \(4 \times 3 = 12\) models (p = 0..3, q = 0..2). Rents 48, imported 24, domestic 60: \((4 + 2 + 5) \times 12 = 132\) models. Twice: 264 models. Models that fail are skipped by <code>try()</code>/<code>next</code>, so the number of rows can be slightly smaller.</p>"""),
  (r"""<p>Hypothetical results for rents:</p>
<table><tr><th>Model</th><th>BIC</th><th>Ljung-Box p</th></tr>
<tr><td>ARIMA(3,1,0), lag2</td><td>−58.1</td><td>0.88</td></tr>
<tr><td>ARIMA(2,1,1), lag2</td><td>−60.3</td><td>0.03</td></tr>
<tr><td>ARIMA(1,1,0), lag2</td><td>−45.0</td><td>0.01</td></tr>
<tr><td>ARIMA(3,1,0), none</td><td>−31.9</td><td>0.40</td></tr></table>
<p>i) Which model has the lowest BIC? ii) Which model does our selection rule choose? iii) Why do we use this rule?</p>""",
   r"""<p>i) ARIMA(2,1,1) with lag2 (−60.3). ii) Our rule (03, chunk <code>arima-chosen</code>) keeps only models with Ljung-Box p ≥ 0.05, then takes the lowest BIC: ARIMA(3,1,0) with lag2 (−58.1). iii) A model whose residuals are autocorrelated leaves predictable information unused, so its forecasts are not optimal; among the well-specified models BIC favours the parsimonious one (penalty \(k\log n\) larger than AIC's \(2k\)), which usually forecasts better out of sample.</p>"""),
  (r"""<p>Our chosen rent model has 7 estimated coefficients (ar1, ar2, ar3, drift, outlier dummy, two driver lags), a log-likelihood of 47.717 and <code>fit$nobs</code> = 106, although the sample has 107 quarters. Compute AIC and BIC as R does (\(k\) = number of coefficients + 1). Why 106 and why +1?</p>""",
   r"""<p>\(k = 7 + 1 = 8\): the +1 is the variance of the shocks \(\sigma^2\), also estimated. 106 = 107 − 1, because \(d = 1\): differencing loses the first observation.</p>
\[AIC = -2(47.717) + 2(8) = -79.43,\qquad BIC = -2(47.717) + 8\ln(106) = -95.43 + 37.31 = -58.13\]
<p>These are exactly the values in our output (−79.43, −58.13). Lower is better; the criteria are negative because the log-likelihood is positive (small residual variance).</p>"""),
  (r"""<p>For the Ljung-Box test the code uses 8 lags and <code>fitdf = p + q</code>. How many degrees of freedom does the test have for ARIMA(3,1,0)? What would happen if we forgot <code>fitdf</code>? Hypothetically \(Q = 2.0\): conclusion?</p>""",
   r"""<p>df = \(8 - (3 + 0) = 5\); 5 % critical value \(\chi^2_{0.95}(5) = 11.07\). The ARMA coefficients are estimated to make the residuals as white as possible, so the residual autocorrelations are smaller than for true white noise; the df correction accounts for this. Without it (df = 8, critical value 15.51) the test would reject too rarely: we would accept bad models. \(Q = 2.0\) gives p = 0.85: no autocorrelation, the model passes.</p>"""),
])

E("Model selection", "make_xreg(): driver forms",
  "Consider the function that builds the regressors of a candidate model (R/functions_models.R).",
  "R/functions_models.R", "make_xreg <- function", "ncol(X) == 0", 2, [
  (r"""<p>Explain the objective of this function. What does it return for <code>make_xreg(data, c("outlier_2000q4"), "mortgage_rate", "lag2")</code>?</p>""",
   r"""<p>It builds the matrix of regressors of one candidate model: the dummy columns of the block, plus the external driver in the requested form. Here: three columns, <code>outlier_2000q4</code> (the cumulated dummy), <code>mortgage_rate_l1</code> and <code>mortgage_rate_l2</code> (lagged levels). <code>arima()</code> differences them, so the model contains \(D_t\), \(\Delta m_{t-1}\) and \(\Delta m_{t-2}\).</p>"""),
  (r"""<p>What do <code>substr(form, 1, 3)</code> and <code>substring(form, 4)</code> return for "sum4"? Would the code need to be modified if we wanted to test 12 lags ("lag12")?</p>""",
   r"""<p>"sum" (the type) and "4" (from the 4th character to the end), converted to the number 4. For "lag12", <code>substring()</code> gives "12", so this function works. But the lag columns <code>_l1</code> ... <code>_l12</code> must exist: <code>load_quarterly()</code> builds only 4 lags (<code>for (k in 1:4)</code>), so that loop must change, otherwise <code>data[, ...]</code> stops with "undefined columns selected".</p>"""),
  (r"""<p>Hypothetical values of the euro-area HICP (100 × log) in two consecutive quarters, columns <code>hicp_ea_l1..l4</code>:<br>quarter \(t\): 120.0, 119.5, 119.0, 118.4<br>quarter \(t-1\): 119.5, 119.0, 118.4, 117.9<br>Compute <code>driver_sum</code> in both quarters and its change. Interpret, and compute the effect on domestic inflation with \(b = 0.0553\).</p>""",
   r"""<p><code>driver_sum</code> = 476.9 in \(t\) and 474.8 in \(t-1\); change = 2.1. The change of the sum of the four lagged levels is \(x_{t-1} - x_{t-5}\) = 120.0 − 117.9 = 2.1: the y-y euro-area inflation of the previous quarter (2.1 %). Effect: \(0.0553 \times 2.1 = 0.116\) pp of domestic quarterly inflation (about 0.46 pp per year).</p>"""),
  (r"""<p>Why does the function return <code>NULL</code> when there is no column? When can this happen?</p>""",
   r"""<p>When the block has no dummy and the form is "none". <code>as.matrix(data[, character(0)])</code> is then a matrix with 0 columns, which <code>arima()</code> would not accept as <code>xreg</code>. Returning <code>NULL</code> means "no regressors"; in <code>arima_drift()</code>, <code>cbind(drift = ..., NULL)</code> then contains only the drift.</p>"""),
  (r"""<p>Why are only lagged values of the driver used (\(x_{t-1}\), never \(x_t\))?</p>""",
   r"""<p>So that the driver is known at the forecast origin: at \(T\), \(x_T\) is observed and gives the regressor of \(h = 1\) (and \(x_{T-1}\), ... for the other lags). With \(x_t\) in the model we would need a forecast of the driver already for \(h = 1\), adding uncertainty. Economically the effects are delayed anyway (rents adjust to the mortgage rate after notice periods; foreign prices pass through with a lag).</p>"""),
])

E("Model selection", "Unit roots and cointegration (03)",
  "Consider the stationarity tests and the Engle-Granger test of 03, sections 4 and 6.",
  "scripts/03_descriptive_analysis.qmd", "unit_roots <- NULL", "kpss_diff  = kpss_d@teststat", 1, [
  (r"""<p>Explain the objective of this loop. Why <code>type = "trend"</code> for the levels and <code>"drift"</code> for the first differences?</p>""",
   r"""<p>It tests whether each series (adjusted blocks, Brent, USD, Brent in CHF) is stationary in levels and in first differences, with ADF (H0: unit root) and KPSS (H0: stationary). Price levels trend upwards, so the level test must include a constant and a trend; otherwise a trend-stationary series would look like a unit root. First differences (inflation) have a non-zero mean but no trend: constant only. KPSS uses "tau" (trend) and "mu" (constant) for the same reason.</p>"""),
  (r"""<p>Hypothetical: for <code>sa_rent</code>, ADF in levels = −1.9 (5 % critical value −3.45), KPSS in levels = 0.31 (critical value 0.146), ADF in differences = −4.2 (critical value −2.88), KPSS in differences = 0.20 (critical value 0.463). Conclusion? What \(d\) do we use?</p>""",
   r"""<p>Levels: ADF −1.9 > −3.45, does not reject the unit root; KPSS 0.31 > 0.146, rejects stationarity: non-stationary. Differences: ADF −4.2 < −2.88 rejects the unit root; KPSS 0.20 < 0.463 does not reject: stationary. The series is I(1), so \(d = 1\): we model quarterly inflation \(\Delta y\), ARIMA(p,1,q).</p>"""),
  (r"""<p>The Engle-Granger test applies <code>urca::ur.df(residuals(lr_trend), type = "none")</code> and compares with −4.10 instead of the usual ADF value. Why "none", and why a different critical value?</p>""",
   r"""<p>OLS residuals with a constant have mean zero by construction, so no constant is needed in the test regression. The residuals come from an estimated regression: OLS picks the coefficients that make them as small (and as stationary-looking) as possible, so the usual ADF critical values would reject too often. MacKinnon (2010) values for 3 variables, 5 %: −3.74 (constant), −4.10 (constant + trend).</p>"""),
  (r"""<p>Our results: −3.18 with a constant only, −5.87 with constant and trend. Conclusion for the oil model?</p>""",
   r"""<p>Constant only: −3.18 > −3.74, no cointegration, there is no stable long-run relation without trend. With trend: −5.87 < −4.10, cointegration: oil products, Brent and USD share a stochastic trend, the gap \(z_t\) is stationary. Hence an error-correction model with the trend in the long-run relation (the trend captures rising taxes and margins).</p>"""),
  (r"""<p>Why do we not use the Johansen test, and why is cointegration irrelevant for the three ARIMA blocks?</p>""",
   r"""<p>Johansen tests the number of cointegrating vectors in a system (VAR/VECM). We estimate one single equation for oil, with Brent and USD exogenous (Granger tests p = 0.33 and 0.26), so Engle-Granger is enough. The ARIMA blocks are univariate models of the differenced series with lagged driver changes as regressors; no long-run levels relation is modelled, so there is nothing to test for cointegration.</p>"""),
])


# ---------------------------------------------------------------------------
E("ARIMA estimation", "fit_arima(): dummies",
  "Consider the first part of our estimation function for the ARIMA blocks (R/functions_models.R).",
  "R/functions_models.R", "fit_arima <- function", "colnames(dummy_growth)[ncol(dummy_growth)] <- name", 2, [
  (r"""<p>Explain the objective of the loop over <code>names(spec$dummies)</code>. What is the difference between what goes into <code>xreg</code> and into <code>dummy_growth</code>?</p>""",
   r"""<p>For each dummy of the block it builds \(D_t\) = 1 inside its period, 0 outside. <code>xreg</code> receives <code>cumsum(D)</code>, the dummy in levels: <code>arima()</code> differences the regressors with \(y\), so in the inflation equation it becomes \(D_t\). <code>dummy_growth</code> stores \(D_t\) itself, used later in <code>arima_forecast()</code> to remove the dummy effect from observed inflation.</p>"""),
  (r"""<p>Quarters 2011Q2, 2011Q3, 2011Q4, 2012Q1 and the impulse dummy <code>outlier_2011q4</code> (from = to = 2011Q4). Write \(D\), <code>cumsum(D)</code> and the first difference of <code>cumsum(D)</code>. What does the dummy do to the level and to inflation?</p>""",
   r"""<p>\(D = (0, 0, 1, 0)\), <code>cumsum</code> = (0, 0, 1, 1), difference = (0, 1, 0) for 2011Q3–2012Q1, i.e. \(D_t\) again. Inflation is shifted in 2011Q4 only; the level is shifted permanently from 2011Q4 on (a level shift, as detected by X-13). Our estimate: −2.0 pp in 2011Q4 (franc peak).</p>"""),
  (r"""<p>The strong-franc dummy covers 2009Q1–2016Q4. How many quarters have \(D = 1\)? In the recursive evaluation, at the origin 2012Q4, what is <code>sum(D)</code>? And for <code>outlier_2023q1</code> at that origin: what does <code>if (sum(D) == 0) next</code> do?</p>""",
   r"""<p>8 years × 4 = 32 quarters. At origin 2012Q4 the sample ends in 2012Q4: 2009Q1–2012Q4 = 16 quarters. For 2023Q1, \(D\) is all zeros: a column of zeros cannot be estimated (singular regressors), so <code>next</code> skips the dummy at that origin.</p>"""),
  (r"""<p>What would change if the order were \(c(p, 0, q)\) instead of \(c(p, 1, q)\)? Would the code need to be modified?</p>""",
   r"""<p>Yes. With \(d = 0\), <code>arima()</code> does not difference: the drift column \(1..n\) would be a linear trend in the level of the series (not a constant growth), <code>arima()</code> would also add an intercept (<code>include.mean = TRUE</code> by default), and <code>cumsum(D)</code> would be a ramp in levels instead of a shift in growth. We would have to enter \(D\) itself, drop or reinterpret the drift, and the forecast functions (which cumulate inflation to levels) would have to change. The number of observations would be \(n\) instead of \(n - 1\).</p>"""),
  (r"""<p>Our estimates for imported goods: strong_franc = −0.429, outlier_2011q4 = −2.00, drift = 0.008. Interpret. What is the cumulated effect of the strong-franc period on the price level? What happens to the dummies in the forecast?</p>""",
   r"""<p>In 2009–2016 imported-goods inflation was 0.43 pp lower per quarter; over 32 quarters about \(32 \times 0.429 = 13.7\) % lower price level. In 2011Q4 an extra one-off fall of 2.0 %. Outside these periods the drift is about zero (0.008 % per quarter). In the forecast \(D = 0\): the deflation of the strong-franc years is not extrapolated, and the level shifts already in the data stay.</p>"""),
])

E("ARIMA estimation", "driver_future(): the driver over the horizon",
  "Consider the function that gives the lagged levels of the driver over the forecast horizon (R/functions_models.R).",
  "R/functions_models.R", "driver_future <- function", "colnames(out) <- colnames(fit$driver_levels)", 2, [
  (r"""<p>Explain the objective of this function and the role of the two loops over <code>j</code> and <code>k</code>.</p>""",
   r"""<p>The forecast needs the regressors \(x_{T+j-k}\) (lag \(k\) of the driver) for each forecast quarter \(j = 1..h\). The loop over \(j\) goes through the horizon, the loop over \(k\) through the lags. If \(T + j - k \le T\) the value is observed; otherwise it is the assumed future path: held at \(x_T\) ("level") or \(x_T + g\,(idx - n)\) ("mean"). With <code>driver_sum</code> the \(K\) lags are summed into one column.</p>"""),
  (r"""<p>Rents: \(K = 2\), path "level". Hypothetically \(x_{T-2} = 1.50\), \(x_{T-1} = 1.50\), \(x_T = 1.25\) (the mortgage rate just fell). Write the matrix <code>out</code> for \(h = 3\).</p>""",
   r"""<table><tr><th>j</th><th>k = 1</th><th>k = 2</th></tr>
<tr><td>1</td><td>\(x_T\) = 1.25</td><td>\(x_{T-1}\) = 1.50</td></tr>
<tr><td>2</td><td>\(x_{T+1}\) = 1.25</td><td>\(x_T\) = 1.25</td></tr>
<tr><td>3</td><td>\(x_{T+2}\) = 1.25</td><td>\(x_{T+1}\) = 1.25</td></tr></table>
<p>Only the first two entries are observed; the future values are held at 1.25.</p>"""),
  (r"""<p>With \(b_1 = 0.972\) and \(b_2 = 0.719\), compute the contribution of the mortgage rate to rent inflation at \(h = 1, 2, 3\).</p>""",
   r"""<p>Contribution \(= b_1 \Delta x_{T+j-1} + b_2 \Delta x_{T+j-2}\) (changes of the columns, the last sample row being \((x_{T-1}, x_{T-2}) = (1.50, 1.50)\)):</p>
<p>\(h=1\): \(0.972 \times (1.25 - 1.50) + 0.719 \times (1.50 - 1.50) = -0.243\) pp<br>
\(h=2\): \(0.972 \times 0 + 0.719 \times (-0.25) = -0.180\) pp<br>
\(h=3\): 0. The rate cut lowers rent inflation for two quarters, then the effect stops because the rate is held constant.</p>"""),
  (r"""<p>Domestic goods: euro-area HICP, \(K = 4\) summed, path "mean", \(g = 0.540\) (average quarterly change since 2000), \(b = 0.0553\). What is the contribution of the driver once all lags are in the future? In % per year?</p>""",
   r"""<p>The change of the sum of 4 lags is \(x_{t-1} - x_{t-5} = 4g = 2.16\). Contribution \(b \times 4g = 0.0553 \times 2.16 = 0.119\) pp per quarter, about 0.48 pp per year: euro-area inflation at its historical average of about 2.2 % per year.</p>"""),
  (r"""<p>What would the domestic forecast look like if we used path "level" for the HICP? Why is "mean" the better assumption?</p>""",
   r"""<p>With "level" the HICP would stay at its last value: zero euro-area inflation from the moment the observed lags run out, so the driver term would be 0 and domestic inflation would converge to the drift alone, 0.022 % per quarter (about 0.09 % per year). This assumes the euro area stops having inflation, which is implausible (ECB target 2 %). For a rate (mortgage rate, exchange rate) holding the level is the natural no-change forecast; for a price index the no-change forecast is constant inflation, i.e. "mean".</p>"""),
])


# ---------------------------------------------------------------------------
E("Forecasting", "arima_forecast(): the optimal forecast",
  "Consider our forecast function for the ARIMA blocks (R/functions_forecast.R).",
  "R/functions_forecast.R", "# 1. Observed ARMA part and residuals", "y[n] + cumsum(dy)", 0, [
  (r"""<p>Explain the objective of this code and the role of the loop over <code>j</code>.</p>""",
   r"""<p>It computes the optimal \(h\)-step forecast of an ARIMA(p,1,q) with drift, dummies and driver. \(x_t\) is observed inflation net of the drift, the dummy effects and the driver contribution: the ARMA part. The loop iterates the ARMA equation forward, \(\hat x_{T+j} = \sum a_i \hat x_{T+j-i} + \sum m_k \hat\varepsilon_{T+j-k}\), with future shocks set to their expectation 0 and past values observed. Then the drift and the future driver contribution are added back (dummies are 0), and inflation is cumulated into log levels from \(y_T\).</p>"""),
  (r"""<p>Domestic goods: AR(1), \(a = 0.4403\), \(\mu = 0.0223\). Hypothetically observed inflation in \(T\) is 0.50 % with a driver contribution of 0.15, the dummy is 0, and the future driver contribution is constant at 0.119. Compute \(x_T\), the forecast inflation for \(h = 1, 2\), and \(\hat y_{T+1}, \hat y_{T+2}\) if \(y_T = 100\).</p>""",
   r"""<p>\(x_T = 0.50 - 0.0223 - 0.15 = 0.3277\)<br>
\(\hat x_{T+1} = 0.4403 \times 0.3277 = 0.1443\), \(\widehat{\Delta y}_{T+1} = 0.1443 + 0.0223 + 0.119 = 0.286\)<br>
\(\hat x_{T+2} = 0.4403 \times 0.1443 = 0.0635\), \(\widehat{\Delta y}_{T+2} = 0.205\)<br>
\(\hat y_{T+1} = 100.286\), \(\hat y_{T+2} = 100.491\).</p>"""),
  (r"""<p>Towards which value does quarterly inflation converge in c)? In % per year? Why?</p>""",
   r"""<p>\(\hat x_{T+h} = a^h x_T \to 0\) because \(|a| &lt; 1\) (stationary AR). So \(\widehat{\Delta y} \to \mu + 0.119 = 0.142\) % per quarter, about 0.57 % per year: the drift plus euro-area inflation at its average. This is the long-run level our domestic forecast settles at (about 0.6 %).</p>"""),
  (r"""<p>Why is the dummy effect subtracted from observed inflation in <code>x</code>? What would go wrong for domestic goods in 2023Q1 without it?</p>""",
   r"""<p>The ARMA part must be computed as in the estimation, where the dummy is a regressor. In 2023Q1 the electricity tariffs raised inflation by 0.96 pp; that jump is explained by the dummy. Without subtracting it, \(x\) in 2023Q1 would contain the jump and the AR term would propagate part of it into the following quarters, and, if the origin is right after it, into the forecast. In the forecast \(D = 0\): the jump does not repeat.</p>"""),
  (r"""<p>Our rent model is ARIMA(3,1,0). Would the code need to be modified for an ARIMA(0,1,1) (the headline benchmark)? What role do the residuals <code>e</code> play then?</p>""",
   r"""<p>No: \(p\) and \(q\) are the lengths of the AR and MA coefficients of the fit, and the inner loops run over <code>seq_len(p)</code> and <code>seq_len(q)</code>, which are empty when the order is 0. For an MA(1), \(\hat x_{T+1} = m_1 \varepsilon_T\): the last observed residual matters for \(h = 1\); from \(h = 2\) on \(\hat x = 0\) and only the drift remains. For the pure AR rent model the residuals are not used at all (\(q = 0\)). We checked in 04 that this code gives the same forecasts as <code>predict()</code> (difference about \(10^{-13}\)).</p>"""),
])

E("Forecasting", "yoy_forecast(): year-on-year inflation",
  "Consider the function that turns forecast log levels into year-on-year inflation (R/functions_forecast.R).",
  "R/functions_forecast.R", "yoy_forecast <- function", "for (j in 1:h) out[j] <- y_all[n + j] - y_all[n + j - 4]", 1, [
  (r"""<p>Explain the objective of the function.</p>""",
   r"""<p>Our target is year-on-year inflation \(\pi_{T+h} = y_{T+h} - y_{T+h-4}\) (y = 100 × log). The function appends the forecast log levels to the observed ones and subtracts, for each forecast quarter, the level four quarters earlier: observed for \(h \le 4\), forecast for \(h &gt; 4\).</p>"""),
  (r"""<p>Hypothetical: last observed \(y_{T-3..T}\) = 100.0, 100.3, 100.5, 100.6; forecasts \(\hat y_{T+1..T+5}\) = 100.9, 101.1, 101.3, 101.5, 101.8. Compute the y-y forecasts for \(h = 1, \dots, 5\).</p>""",
   r"""<p>\(h=1\): 100.9 − 100.0 = 0.9; \(h=2\): 101.1 − 100.3 = 0.8; \(h=3\): 101.3 − 100.5 = 0.8; \(h=4\): 101.5 − 100.6 = 0.9; \(h=5\): 101.8 − 100.9 = 0.9 (the comparison level is now a forecast).</p>"""),
  (r"""<p>For \(n = 107\) and \(h = 3\), which positions of <code>y_all</code> does the loop subtract? In <code>aggregate_headline()</code> the same is written without a loop, <code>y[n + 1:h - 4]</code>: what does <code>n + 1:h - 4</code> evaluate to? Careful with operator precedence.</p>""",
   r"""<p>The loop: positions 108 − 104, 109 − 105, 110 − 106. <code>:</code> has higher precedence than <code>+</code> and <code>-</code>: <code>n + (1:3) - 4</code> = 104, 105, 106, i.e. \(T-3, T-2, T-1\) for targets \(T+1, T+2, T+3\), the same positions. If R evaluated <code>(n + 1):(h - 4)</code> instead, we would get the sequence 108:−1, which is wrong.</p>"""),
  (r"""<p>Why does the y-y forecast at short horizons depend strongly on the observed data, and how does this explain the oil forecast of +17.8 % in 2026Q4 followed by a fall in 2027?</p>""",
   r"""<p>For \(h \le 4\) three of the four quarters of the y-y change are already observed. Brent and the USD rate rose in the year to 2026Q3, so oil prices are already well above their level of a year earlier: +17.8 % y/y in 2026Q4. With Brent and USD held constant, the forecast quarter-on-quarter changes are small, so once the observed increases drop out of the 4-quarter window (2027), y-y oil inflation falls back to about the trend (1.6 %). This is the main reason headline falls from 0.93 % to about 0.7 % in 2027.</p>"""),
  (r"""<p>Would the code need to be modified for monthly data?</p>""",
   r"""<p>Yes: the lag 4 is the number of quarters in a year; with monthly data it would be 12 (<code>y_all[n + j - 12]</code>) and \(y_{hist}\) must contain at least 12 observations. Better to write it with a frequency argument.</p>"""),
])

E("Aggregation", "aggregate_headline(): chain-linking",
  "Consider the aggregation of the four block forecasts to headline CPI (R/functions_forecast.R).",
  "R/functions_forecast.R", "aggregate_headline <- function", "y[n + 1:h] - y[n + 1:h - 4]", 1, [
  (r"""<p>Explain the objective of the loop over <code>j</code> and write the formula.</p>""",
   r"""<p>It computes the headline index level of each forecast quarter as the BFS does: chained every year, with the base in Q4 of the previous year (quarter containing December):</p>
\[P^{cpi}_t = P^{cpi}_{Q4} \cdot \frac{\sum_i w_i\, P^i_t / P^i_{Q4}}{\sum_i w_i}\]
<p><code>base</code> is the position of Q4 of the previous year in <code>dates</code>. Its levels are observed if the Q4 is in the sample, and forecast otherwise; the loop runs in date order, so a forecast Q4 is computed before it is used.</p>"""),
  (r"""<p>Hypothetical two-block economy, weights A = 60, B = 40. Observed 2026Q4: CPI = A = B = 100. Forecasts: 2027Q1 A = 101, B = 99.5; 2027Q4 A = 102, B = 99; 2028Q1 A = 103.02, B = 99.495. Compute the headline level in 2027Q1, 2027Q4 and 2028Q1.</p>""",
   r"""<p>2027Q1 (base 2026Q4): \(100 \times (60 \times 1.01 + 40 \times 0.995)/100 = 100.4\)<br>
2027Q4 (base 2026Q4): \(100 \times (60 \times 1.02 + 40 \times 0.99)/100 = 100.8\)<br>
2028Q1 (base 2027Q4, forecast): ratios A 103.02/102 = 1.010, B 99.495/99 = 1.005; \(100.8 \times (60 \times 1.01 + 40 \times 1.005)/100 = 100.8 \times 1.008 = 101.61\).</p>"""),
  (r"""<p>Compute headline y-y inflation in 2028Q1 (100 × log). Is the level of 2027Q1 used here observed or forecast?</p>""",
   r"""<p>\(\pi = 100 \ln(101.61/100.4) = 1.19\) %. 2028Q1 is \(h = 5\), so <code>y[n + 5 - 4]</code> = position \(n + 1\): the forecast level of 2027Q1 computed by the loop, not an observed one.</p>"""),
  (r"""<p>Why can we not just take the weighted average of the four block y-y inflation rates? Why divide by <code>sum(w)</code>?</p>""",
   r"""<p>The CPI is a chain index: the weights apply to price changes since the previous December, and change each year. A y-y change spans two years (two baskets), and the block price levels have drifted apart since the base, so a weighted average of y-y rates is only an approximation. The chained formula reproduces the BFS method; in 04 it rebuilds published headline inflation with a mean gap of 0.016 pp. <code>sum(w)</code>: the weights are in % and may not add exactly to 100 (rounding), so we normalise.</p>"""),
  (r"""<p>The forecasts of the blocks are in \(100 \log\). Why <code>exp(fc_y[[b]] / 100)</code>, and which weights are used for 2027 and 2028?</p>""",
   r"""<p>The formula needs index levels: \(\exp(y/100)\) undoes \(y = 100\ln P\) (the forecasts include the seasonal component, so they are levels of the published, unadjusted index). The weights are those of the last observed year (2026), held fixed over the horizon (random walk on the weights).</p>"""),
])


# ---------------------------------------------------------------------------
E("Oil ECM", "fit_ecm() and the Engle-Granger steps",
  "Consider the estimation of the oil error-correction model (R/functions_models.R).",
  "R/functions_models.R", "fit_ecm <- function", "oil = oil, brent = brent, usd = usd)", 1, [
  (r"""<p>Explain the objective of the function and the two steps.</p>""",
   r"""<p>Engle-Granger two-step ECM for oil products. Step 1: long-run relation by OLS in levels, \(oil_t = b_0 + b_1 brent_t + b_2 usd_t + \zeta t + z_t\); the residual \(z_t\) is the deviation from equilibrium. Step 2: short-run equation by OLS on first differences, with \(z_{t-1}\) (error-correction term), the current changes of Brent and USD and one lag of each change. Returns both regressions and the data the forecast needs.</p>"""),
  (r"""<p>The sample has 107 quarters. How many observations are used in step 1 and step 2? How many coefficients does step 2 estimate?</p>""",
   r"""<p>Step 1: 107. Step 2: the differences lose the first quarter and the lags lose one more, so 105 (rows with <code>NA</code> are dropped by <code>lm()</code>). Step 2 has 7 coefficients: constant, \(\alpha\), \(\Delta brent_t\), \(\Delta usd_t\), \(\Delta oil_{t-1}\), \(\Delta brent_{t-1}\), \(\Delta usd_{t-1}\).</p>"""),
  (r"""<p>Our estimate \(\alpha = -0.4507\). Interpret it and compute the half-life of a deviation from equilibrium.</p>""",
   r"""<p>\(\alpha &lt; 0\): if oil products are above their long-run level, they fall back; 45 % of the gap is closed each quarter. After \(k\) quarters the gap is \((1 - 0.4507)^k\) of its initial size: \(0.5493^k = 0.5 \Rightarrow k = \ln 0.5/\ln 0.5493 = 1.16\) quarters.</p>"""),
  (r"""<p>Long run: Brent 0.424, USD 0.602, trend 0.411. Short run: \(\Delta brent_t\) 0.299. Brent rises permanently by 50 %. Compute the immediate and the long-run effect on oil product prices.</p>""",
   r"""<p>In logs × 100: \(100\ln 1.5 = 40.55\). Immediate (same quarter): \(0.299 \times 40.55 = 12.1\) %. Long run: \(0.424 \times 40.55 = 17.2\) %. The rest of the adjustment comes through \(\alpha\) over the following quarters. Elasticities below 1 because taxes and margins per litre do not move with crude.</p>"""),
  (r"""<p>What does <code>lag_k()</code> do, and why do we not use R's <code>lag()</code>? Why <code>c(NA, diff(oil))</code> rather than <code>diff(oil)</code>?</p>""",
   r"""<p><code>lag_k(x)</code> = <code>c(NA, x[1:(n - 1)])</code>: the value one quarter earlier, with <code>NA</code> first (our helper in <code>functions_data.R</code>). R's <code>stats::lag()</code> on a plain vector does not shift the values (it only changes the time attributes of a <code>ts</code>), so <code>ect_l1</code> would equal <code>ect</code> and the ECM would use \(z_t\) instead of \(z_{t-1}\). <code>c(NA, diff(oil))</code> keeps all columns of <code>sr_data</code> at length \(n\) and aligned by quarter; <code>lm()</code> drops the incomplete rows.</p>"""),
])

E("Oil ECM", "ecm_forecast(): forecasting oil products",
  "Consider the forecast recursion of the oil ECM (R/functions_forecast.R).",
  "R/functions_forecast.R", "ecm_forecast <- function", "usd_prev   <- usd_fc[j]", 2, [
  (r"""<p>Explain the three equations iterated in the loop.</p>""",
   r"""<p>(1) Short run: \(\widehat{\Delta oil}_{T+j} = c + \alpha z_{T+j-1} + \lambda_b \Delta brent_{T+j} + \lambda_s \Delta usd_{T+j} + \phi \Delta oil_{T+j-1} + \lambda_{b1} \Delta brent_{T+j-1} + \lambda_{s1} \Delta usd_{T+j-1}\). (2) Level: \(oil_{T+j} = oil_{T+j-1} + \Delta oil_{T+j}\). (3) New gap: \(z_{T+j} = oil_{T+j} - b_0 - b_1 brent_{T+j} - b_2 usd_{T+j} - \zeta (T+j)\). Then every "previous" value moves one quarter forward.</p>"""),
  (r"""<p>Hypothetical origin: \(z_T = 2.0\) (oil 2 % above equilibrium), \(\Delta oil_T = 1.5\), \(\Delta brent_T = 5.0\), \(\Delta usd_T = 0.5\); Brent and USD are random walks. With \(c = 0.355\), \(\alpha = -0.4507\), \(\phi = 0.1523\), \(\lambda_{b1} = 0.0298\), \(\lambda_{s1} = -0.0424\), compute \(\widehat{\Delta oil}_{T+1}\).</p>""",
   r"""<p>Random walk: \(\Delta brent_{T+1} = \Delta usd_{T+1} = 0\).</p>
\[0.355 - 0.4507(2.0) + 0.1523(1.5) + 0.0298(5.0) - 0.0424(0.5) = 0.355 - 0.901 + 0.228 + 0.149 - 0.021 = -0.190\]
<p>Oil prices fall by 0.19 % in \(T+1\): the error correction dominates the momentum.</p>"""),
  (r"""<p>Compute the new gap \(z_{T+1}\) (trend coefficient \(\zeta = 0.411\)). Why does the trend appear?</p>""",
   r"""<p>Brent and USD unchanged, so \(z_{T+1} = z_T + \Delta oil_{T+1} - \zeta = 2.0 - 0.190 - 0.411 = 1.40\). The equilibrium level rises by \(\zeta\) each quarter (the code uses \(\zeta (n + j)\)): taxes and margins keep rising, so the gap closes both because oil falls and because the equilibrium moves up.</p>"""),
  (r"""<p>Where would oil inflation converge with Brent and USD constant? Why?</p>""",
   r"""<p>To the trend \(\zeta = 0.411\) % per quarter, about 1.6 % per year. In the long run the gap is constant, so \(oil\) must grow like its equilibrium, which with constant Brent and USD grows by \(\zeta\) per quarter. This is the oil inflation in our forecast after 2027.</p>"""),
  (r"""<p>What are <code>brent_fc</code> and <code>usd_fc</code>? How is the oil scenario of 06 run with this function?</p>""",
   r"""<p>The assumed log levels of Brent and CHF/USD for \(T+1..T+h\), vectors of length \(h\). For the point forecast both are <code>random_walk()</code> (last value repeated). In 06, <code>brent_fc</code> = random walk + 40.55 from 2027Q1 (a 50 % jump): \(\Delta brent = 40.55\) in that quarter enters the short-run equation, and the higher Brent level raises the equilibrium. The other blocks are unchanged and the headline is re-aggregated.</p>"""),
])


# ---------------------------------------------------------------------------
E("Evaluation", "The recursive evaluation loop (05)",
  "Consider the recursive forecasting loop of 05_evaluation.qmd.",
  "scripts/05_evaluation.qmd", "recursive <- NULL", "recursive <- rbind(recursive, rows)", 1, [
  (r"""<p>Explain the objective of this loop. What kind of window is used?</p>""",
   r"""<p>Pseudo out-of-sample evaluation: at every origin \(t\) from 2012Q4 to 2026Q2 we use only data up to \(t\) (<code>hist = q[1:t, ]</code>, expanding window from 2000Q1), re-run X-13, re-estimate the four block models and the benchmarks, forecast \(h = 1..12\), and store the forecasts with the information at the origin. Comparing them later with the outcomes measures how well the whole procedure would have forecast in real time.</p>"""),
  (r"""<p>There are 55 origins. How many evaluated forecasts are there at \(h = 1\), at \(h = 12\), and in total over all horizons? (The last observation is 2026Q3.)</p>""",
   r"""<p>At horizon \(h\) the last \(h - 1\) origins have no outcome: \(56 - h\) forecasts. \(h = 1\): 55, \(h = 12\): 44. Total \(\sum_{h=1}^{12}(56 - h) = 672 - 78 = 594\).</p>"""),
  (r"""<p>How many times is X-13 run, and how many models are estimated, over the whole loop?</p>""",
   r"""<p>Per origin: X-13 on the 4 blocks (in <code>fit_blocks()</code>) + 1 on headline = 5; models: ECM + 3 ARIMA + 2 headline benchmarks = 6. Over 55 origins: 275 X-13 runs and 330 models. This is why 05 is the slow part of the project.</p>"""),
  (r"""<p>What are <code>rw</code> and <code>mean</code>? Why are they constant across horizons?</p>""",
   r"""<p><code>rw</code>: the y-y inflation observed at the origin, used as the forecast for every horizon (random walk). <code>mean</code>: the average y-y inflation from 2000 to the origin (white-noise benchmark; \(1 - MSFE_{model}/MSFE_{mean}\) is the predictive \(R^2\)). Neither model has dynamics, so the same number is used for all 12 horizons.</p>"""),
  (r"""<p>Is this evaluation fully real-time? Name two reasons why it may be slightly favourable to our model.</p>""",
   r"""<p>No. (1) We use today's data vintage, not the data published at each origin (CPI revisions are small, but the weights and seasonal factors would have differed). (2) The model orders, drivers and dummies were chosen on the full sample up to 2026, i.e. with knowledge of the future; at each origin only the coefficients are re-estimated. Also the outlier dummy dates come from the full-sample X-13.</p>"""),
])

E("Evaluation", "Absolute standards: MZ, unbiasedness, efficiency",
  "Consider the tests of the absolute standards in 05_evaluation.qmd.",
  "scripts/05_evaluation.qmd", "for (h in 1:H) {", "t_weak   <- weak_efficiency(d$error, h)", 0, [
  (r"""<p>Write the three regressions and their null hypotheses.</p>""",
   r"""<p>MZ: \(\pi_{t+h} = a + b\,\hat\pi_{t+h|t} + u\), H0: \(a = 0, b = 1\).<br>
Unbiasedness: \(e_{t+h|t} = \tau + u\), H0: \(\tau = 0\).<br>
Strong efficiency: \(e_{t+h|t} = \beta_0 + \beta_1\hat\pi_{t+h|t} + \beta_2\pi_t + \beta_3\Delta_4 brent_t + \beta_4 e_{t|t-h} + u\), H0: all \(\beta = 0\).</p>"""),
  (r"""<p>Write \(R\) and \(r\) for each Wald test, the degrees of freedom and the 5 % critical values.</p>""",
   r"""<p>MZ: \(R = I_2\), \(r = (0, 1)'\), \(\chi^2(2)\), 5.99. Unbiasedness: \(R = 1\), \(r = 0\), \(\chi^2(1)\), 3.84. Strong efficiency: \(R = I_5\), \(r = 0_5\), \(\chi^2(5)\), 11.07.</p>"""),
  (r"""<p>Hypothetically at \(h = 4\): mean error −0.128, HAC standard error 0.244. Compute the t-statistic, the Wald statistic and conclude. Why does the code use <code>sign(mean(d$error)) * sqrt(stat)</code>?</p>""",
   r"""<p>\(t = -0.128/0.244 = -0.52\), \(W = t^2 = 0.28 &lt; 3.84\): not rejected (p ≈ 0.60), the forecasts are unbiased at \(h = 4\). With one restriction \(W = t^2\), so \(\sqrt{W}\) with the sign of the mean error gives back the signed t-statistic (negative = we over-predict on average).</p>"""),
  (r"""<p>Why Newey-West with \(h - 1\) lags? What happens with plain OLS standard errors?</p>""",
   r"""<p>\(h\)-step errors of consecutive origins share \(h-1\) future shocks, so they are autocorrelated up to lag \(h-1\) (MA(\(h-1\))) even if the forecast is optimal. OLS standard errors assume independent errors, are too small, and the tests would reject too often. Newey-West (Bartlett weights, \(h-1\) lags) corrects the covariance matrix.</p>"""),
  (r"""<p>At \(h = 4\) there are 52 forecasts but only 48 in the strong-efficiency regression. Why? How many at \(h = 12\)?</p>""",
   r"""<p><code>error_lag</code> is the error of the forecast made \(h\) quarters before the origin, whose target is the origin. For the first \(h\) origins this forecast does not exist (it would start before 2012Q4): \(52 - 4 = 48\). At \(h = 12\): \(44 - 12 = 32\). <code>lm()</code> drops these rows (<code>NA</code>).</p>"""),
])

E("Evaluation", "newey_west() and wald_hac()",
  "Consider our hand-written Newey-West covariance (R/functions_evaluation.R).",
  "R/functions_evaluation.R", "newey_west <- function", "c(stat = stat, p = pchisq", 1, [
  (r"""<p>Explain the objective of <code>newey_west()</code> and write its formula.</p>""",
   r"""<p>Covariance matrix of OLS coefficients robust to heteroskedasticity and autocorrelation:</p>
\[\hat V = (X'X)^{-1}\hat S(X'X)^{-1}\tfrac{n}{n-k},\quad \hat S = \sum_t u_t^2 x_t x_t' + \sum_{j=1}^{L} w_j \sum_t u_t u_{t-j}(x_t x_{t-j}' + x_{t-j} x_t')\]"""),
  (r"""<p>For \(h = 4\), what is <code>lag</code> and what are the weights \(w_j\)? Why do the weights decline?</p>""",
   r"""<p><code>lag</code> = \(h - 1 = 3\); \(w_j = 1 - j/4\): 0.75, 0.50, 0.25. Bartlett weights give less weight to far autocovariances (estimated less precisely) and guarantee that \(\hat S\) is positive semi-definite, so standard errors are always defined.</p>"""),
  (r"""<p>Unbiasedness regression (constant only, \(x_t = 1\)). Hypothetically \(n = 4\) residuals \(u = (0.5, -0.2, 0.3, -0.6)\), lag = 1. Compute \(\hat S\), \(\hat V\) (without the \(n/(n-k)\) factor) and the HAC standard error.</p>""",
   r"""<p>Lag 0: \(\sum u_t^2 = 0.25 + 0.04 + 0.09 + 0.36 = 0.74\).<br>
Lag 1 (\(w_1 = 0.5\)): \(\sum u_t u_{t-1} = (-0.2)(0.5) + (0.3)(-0.2) + (-0.6)(0.3) = -0.10 - 0.06 - 0.18 = -0.34\); term \(0.5 \times 2 \times (-0.34) = -0.34\).<br>
\(\hat S = 0.74 - 0.34 = 0.40\); \(X'X = n = 4\): \(\hat V = 0.40/16 = 0.025\), se = 0.158. (With \(n/(n-k) = 4/3\): 0.0333, se 0.183.)</p>"""),
  (r"""<p>What do the two loops and the variable <code>cross</code> compute in the code?</p>""",
   r"""<p>First loop: <code>u[t]^2 * X[t, ] %*% t(X[t, ])</code> adds \(u_t^2 x_t x_t'\) (lag 0, White). Second loop, for each lag \(j\) and \(t = j+1..n\): <code>cross</code> = \(u_t u_{t-j} x_t x_{t-j}'\), and <code>w * (cross + t(cross))</code> adds both cross terms with the Bartlett weight. <code>X[t, ] %*% t(X[t, ])</code> is a \(k \times k\) outer product.</p>"""),
  (r"""<p>In <code>wald_hac()</code>, write the statistic and explain each part of the code.</p>""",
   r"""<p>\(W = (R\hat\beta - r)'(R\hat V R')^{-1}(R\hat\beta - r) \sim \chi^2(q)\). <code>V</code> = Newey-West with \(h - 1\) lags; <code>diff</code> = \(R\hat\beta - r\); <code>solve()</code> inverts \(R\hat VR'\); df = <code>nrow(R)</code> = number of restrictions; p-value = upper tail, <code>pchisq(..., lower.tail = FALSE)</code>.</p>"""),
])

E("Evaluation", "ljung_box() and weak_efficiency()",
  "Consider our Ljung-Box test and the weak-efficiency test (R/functions_evaluation.R).",
  "R/functions_evaluation.R", "ljung_box <- function", "c(stat = Q, p = pchisq(Q, df = m - fitdf", 1, [
  (r"""<p>Write the Ljung-Box statistic and explain how <code>rho[k]</code> is computed.</p>""",
   r"""\[Q = T(T+2)\sum_{k=1}^{m}\frac{\hat\rho_k^2}{T-k} \sim \chi^2(m - \text{fitdf})\]
<p><code>dev</code> = deviations from the mean; \(\hat\rho_k = \sum_{t=k+1}^{T} dev_t\, dev_{t-k} / \sum_t dev_t^2\): <code>dev[(k+1):n] * dev[1:(n-k)]</code> pairs each value with the one \(k\) periods earlier. H0: no autocorrelation up to lag \(m\).</p>"""),
  (r"""<p>Hypothetically 55 one-step errors with \(\hat\rho_1..\hat\rho_4\) = 0.20, 0.10, −0.05, 0.05. Compute \(Q\) with \(m = 4\) and conclude.</p>""",
   r"""\[Q = 55 \cdot 57 \left(\frac{0.04}{54} + \frac{0.01}{53} + \frac{0.0025}{52} + \frac{0.0025}{51}\right) = 3135 \times 0.001027 = 3.22\]
<p>\(\chi^2(4)\) 5 % critical value 9.49: not rejected (p = 0.52). The one-step errors are white noise: weak efficiency holds at \(h = 1\).</p>"""),
  (r"""<p>Weak efficiency at \(h = 4\): which model is fitted to the errors, how many lags does the Ljung-Box test use and with how many degrees of freedom?</p>""",
   r"""<p>An MA(3) (= MA(\(h-1\))) by maximum likelihood (CSS if it fails). Ljung-Box on its residuals with \(h - 1 + 4 = 7\) lags and <code>fitdf</code> = 3: \(\chi^2(4)\). H0: the errors are at most MA(3), as they should be for an optimal 4-step forecast.</p>"""),
  (r"""<p>Our result at \(h = 4\): Q = 11.74, p = 0.019. Interpret. Why can this happen in our evaluation period?</p>""",
   r"""<p>Rejected at 5 %: the 4-step errors have more autocorrelation than an MA(3), so past errors could have been used to improve the forecasts. In 2021–2023 we under-predicted inflation for many consecutive quarters (persistent misses during the surge), which creates this autocorrelation at medium horizons.</p>"""),
  (r"""<p>Where else is <code>ljung_box()</code> used, and with which <code>fitdf</code>?</p>""",
   r"""<p>In 03 (model selection in <code>select_arima()</code>, 8 lags, <code>fitdf = p + q</code>; ECM lag choice, 8 lags), in 04 (residuals, 8 lags, <code>fitdf</code> = number of AR + MA terms; ARCH test on squared residuals, 4 lags, no correction), and in 05 through <code>weak_efficiency()</code> (h = 1: on the errors; h &gt; 1: on the residuals of an MA(h−1), <code>fitdf = h - 1</code>). It gives the same values as <code>Box.test(type = "Ljung-Box")</code>; we wrote it by hand following the course (eq. 21).</p>"""),
])

E("Evaluation", "dm_test(): Diebold-Mariano",
  "Consider our Diebold-Mariano test (R/functions_evaluation.R), used against each benchmark in 05.",
  "R/functions_evaluation.R", "dm_test <- function", "c(stat = stat, p = 2 * pnorm(-abs(stat)))", 1, [
  (r"""<p>Explain the objective of the function and the null hypothesis.</p>""",
   r"""<p>It tests whether two forecasts are equally accurate. Loss differential \(d_t = L(e_{1,t}) - L(e_{2,t})\) (squared or absolute errors), H0: \(E(d_t) = 0\). \(DM = \bar d / \sqrt{\widehat{lrv}/n} \sim N(0,1)\). Negative = our model (e1) has smaller losses.</p>"""),
  (r"""<p>Hypothetically at \(h = 2\): \(n = 54\), \(\bar d = -0.10\), \(\hat\gamma_0 = 0.25\), \(\hat\gamma_1 = 0.05\). Compute the long-run variance, DM and conclude at 5 %.</p>""",
   r"""<p>\(\widehat{lrv} = \hat\gamma_0 + 2(1 - 1/2)\hat\gamma_1 = 0.25 + 0.05 = 0.30\)<br>
\(DM = -0.10/\sqrt{0.30/54} = -0.10/0.0745 = -1.34\), p = 0.18. Not significant: our model has smaller losses, but we cannot reject equal accuracy.</p>"""),
  (r"""<p>Same numbers at \(h = 1\): what changes and why?</p>""",
   r"""<p>For \(h = 1\) no autocovariance is used (<code>seq_len(0)</code> is empty): \(\widehat{lrv} = 0.25\), \(DM = -0.10/\sqrt{0.25/54} = -1.47\), p = 0.14. One-step errors are not overlapping, so \(d_t\) is (under H0) not autocorrelated; for \(h\)-step forecasts \(d_t\) is MA(\(h-1\)) and its variance needs \(h - 1\) autocovariances.</p>"""),
  (r"""<p>If our MSFE is 0.30 and the AR(1)'s is 0.33 at some horizon, what is the MSFE ratio and \(\bar d\) with squared loss?</p>""",
   r"""<p>Ratio = 0.30/0.33 = 0.91: our model's mean squared error is 9 % lower. \(\bar d = \frac1n\sum(e_1^2 - e_2^2) = 0.30 - 0.33 = -0.03\). The DM test asks whether this −0.03 is significantly different from 0.</p>"""),
  (r"""<p>Our results against the AR(1): ratios 0.76 at \(h = 1\) (p = 0.09) and 0.93–0.98 afterwards (p > 0.40). Interpret. Why is the standard DM test valid here, and what correction did we not use?</p>""",
   r"""<p>Our model is more accurate at every horizon, clearly one quarter ahead (significant at 10 %), only slightly at longer horizons, and with about 50 forecasts these small differences are not significant. DM is valid because the models are not nested (the bottom-up model does not contain the AR(1) on headline as a special case); for nested models Clark-West would be needed. We use the normal distribution without the Harvey-Leybourne-Newbold small-sample correction.</p>"""),
])


# ---------------------------------------------------------------------------
E("Density and scenario", "The density forecast (06)",
  "Consider the density forecast of 06_forecasting.qmd.",
  "scripts/06_forecasting.qmd", "evaluation <- read_data(", "density$prob_negative", 0, [
  (r"""<p>Explain the objective of this code. Where do the standard deviations come from?</p>""",
   r"""<p>Out-of-sample density (course 2.5.2 II): \(\pi_{T+h} \sim N(\hat\pi_{T+h|T}, \hat\sigma_h^2)\) with \(\hat\sigma_h^2 = \frac1P\sum(e_{t+h|t} - \bar e_h)^2\), the variance of our out-of-sample errors at horizon \(h\) from 05 (<code>var_error</code> in <code>eval_absolute.csv</code>). The code builds the 5, 16, 50, 84 and 95 % quantiles and two probabilities.</p>"""),
  (r"""<p>At \(h = 4\) (2027Q3): point forecast 0.671, <code>var_error</code> = 0.928. Compute the standard deviation and the 68 % and 90 % bands.</p>""",
   r"""<p>sd = \(\sqrt{0.928} = 0.963\).<br>68 %: \(0.671 \pm 0.963\) = [−0.29, 1.63].<br>90 %: \(0.671 \pm 1.645 \times 0.963\) = [−0.91, 2.26]. These are the values in <code>forecast_headline.csv</code>.</p>"""),
  (r"""<p>Compute the probability that inflation is within 0–2 % and that it is negative at \(h = 4\).</p>""",
   r"""<p>\(P(0 \le \pi \le 2) = \Phi\!\left(\frac{2 - 0.671}{0.963}\right) - \Phi\!\left(\frac{-0.671}{0.963}\right) = \Phi(1.38) - \Phi(-0.70) = 0.916 - 0.243 = 0.67\).<br>\(P(\pi &lt; 0) = \Phi(-0.70) = 0.24\).</p>"""),
  (r"""<p>Why do we use the variance of the out-of-sample errors rather than the variance of the model residuals?</p>""",
   r"""<p>The residual variance only reflects one-quarter shocks of one block; it ignores parameter uncertainty, the re-estimated seasonal adjustment, the driver assumptions, model misspecification, and how errors cumulate over \(h\) quarters and across four blocks. Our past errors at each horizon contain all of these, because they are the errors the whole procedure really made. They also give a variance per horizon directly, without a formula for \(\text{Var}(e_{T+h})\).</p>"""),
  (r"""<p>Why \(\frac1P\sum(e - \bar e)^2\) and not the MSFE? Name one limitation of this density.</p>""",
   r"""<p>The density is centred on the point forecast; the course formula measures dispersion around the mean error. Our mean errors are tiny (−0.13 at most), so the MSFE would be almost the same (0.944 instead of 0.928 at \(h = 4\)). Limitations: normal and symmetric (no skew, no fat tails); variance estimated on 2012–2026, which includes very large shocks (floor removal, COVID, the surge), so the bands may be wide; about 50 errors per horizon.</p>"""),
])

E("Density and scenario", "The oil price scenario (06)",
  "Consider the Brent scenario of 06_forecasting.qmd.",
  "scripts/06_forecasting.qmd", "ecm <- point$fits$ecm", "shock_pi    <- aggregate_headline", 0, [
  (r"""<p>Explain the objective of this code, step by step.</p>""",
   r"""<p>Conditional forecast: headline inflation if Brent rises permanently by 50 % from 2027Q1. We take the fitted ECM and the X-13 results of the point forecast, build the Brent path (random walk plus the jump), re-forecast oil products with <code>ecm_forecast()</code>, add the seasonal component back, replace the oil block in the block forecasts, and re-aggregate with the same weights. USD/CHF and the other blocks are unchanged.</p>"""),
  (r"""<p>What does <code>ifelse(fc_dates &gt;= oil_shock_date, log100(1 + oil_shock_size / 100), 0)</code> give for the 12 quarters? Compute the value.</p>""",
   r"""<p>0 for 2026Q4, and \(100\ln(1.5) = 40.55\) for every quarter from 2027Q1 to 2029Q3, added to the log level of Brent: Brent is 50 % higher permanently, so \(\Delta brent = 40.55\) in 2027Q1 and 0 afterwards.</p>"""),
  (r"""<p>Oil products weigh about 2 % of the basket. With an immediate oil price rise of 12.1 % and a long-run rise of 17.2 %, give a rough estimate of the effect on headline y-y inflation in 2027.</p>""",
   r"""<p>About weight × change in oil inflation: \(0.02 \times 12\) ≈ 0.25 pp in 2027Q1, rising towards \(0.02 \times 17\) ≈ 0.35–0.4 pp as the ECM adjusts. Our result: +0.26 pp in 2027Q1, up to +0.41 pp in 2027Q3.</p>"""),
  (r"""<p>Why does the effect disappear in 2028 although the shock is permanent?</p>""",
   r"""<p>The price level of oil products stays higher, but y-y inflation compares with the level four quarters earlier. From 2028Q1 the comparison level already contains the shock, so the y-y change is back to the baseline (the effect in 2028 is about 0). A permanent level shock gives a temporary inflation effect.</p>"""),
  (r"""<p>Name two limitations of this scenario.</p>""",
   r"""<p>(1) Only the direct effect through oil products: indirect effects (transport and production costs passing into imported and domestic goods, wages) are ignored, so it is a lower bound. (2) It is partial: USD/CHF and the euro-area drivers do not react, while an oil shock would also move euro-area inflation and possibly the franc and SNB policy. It is also a point forecast only (no density for the scenario).</p>"""),
])


# ---------------------------------------------------------------------------
E("Data and seasonality", "x13_adjust(): seasonal adjustment",
  "Consider our seasonal adjustment function (R/functions_seasonal.R), used for every block in 03–06.",
  "R/functions_seasonal.R", "x13_adjust <- function", "list(model = m", 3, [
  (r"""<p>Explain the objective of the function and the options passed to <code>seas()</code>.</p>""",
   r"""<p>It seasonally adjusts one quarterly price index with X-13ARIMA-SEATS and forecasts its seasonal component. <code>transform.function = "log"</code>: multiplicative model (we work in logs). <code>seats.appendfcst = "yes"</code> and <code>forecast.maxlead = h</code>: SEATS also gives the seasonal factors for the next \(h\) quarters. <code>seats.save = "s10"</code>: return the seasonal factors. Other defaults: automatic ARIMA model and outlier detection.</p>"""),
  (r"""<p>Hypothetically the index is 101.2 and the seasonal factor <code>s10</code> = 1.008. Compute <code>sf</code>, the log level \(y\) and <code>sa</code>.</p>""",
   r"""<p>\(sf = 100\ln(1.008) = 0.797\); \(y = 100\ln(101.2) = 461.71\); \(sa = 461.71 - 0.797 = 460.91\). The quarter is seasonally high by about 0.8 %, so the adjusted series is lower.</p>"""),
  (r"""<p>What happens for rents? Would the code need to be modified?</p>""",
   r"""<p>X-13 finds no seasonality in rents (also our F-test: p = 0.59), so it does not adjust and <code>series(m, "s10")</code> returns <code>NULL</code>. The code already handles this: <code>sf = 0</code>, so <code>sa</code> equals the log level and <code>sf_fc</code> is 0. No modification needed.</p>"""),
  (r"""<p>Why is <code>sf_fc</code> needed in the forecast? What would go wrong without it?</p>""",
   r"""<p>The models forecast the adjusted series, but our target is published (unadjusted) headline y-y inflation. <code>sf_fc</code> is added back to each block's forecast before aggregation. Without it the forecast levels would be adjusted and y-y comparisons would mix adjusted forecasts with unadjusted observed levels four quarters earlier (for \(h \le 4\)), creating spurious seasonal swings in the forecast of y-y inflation.</p>"""),
  (r"""<p>Why did we choose X-13 rather than quarter dummies in the ARIMA?</p>""",
   r"""<p>The seasonal pattern of imported goods changes over time: our F-test on two halves shows it weakening strongly (Q3 from −2.64 to −1.13, Q4 from +1.84 to +0.23) as sales lose importance. Fixed dummies assume a constant pattern; X-13 lets the seasonal component evolve. After adjustment the QS test no longer finds seasonality (p = 0.063 imported, 0.936 domestic).</p>"""),
])

E("Data and seasonality", "Recovering the imported weight (02)",
  "Consider how we recover the imported weight before 2016 in 02_dta_cleaning.qmd.",
  "scripts/02_dta_cleaning.qmd", "december <- cpi_index_clean[month_of", "w_recovered$w_imported_rec[i] <- 100 * sum(x * y) / sum(x^2)", 1, [
  (r"""<p>Explain the objective of this code and derive the regression.</p>""",
   r"""<p>The BFS publishes the domestic and imported weights only from 2016. Within a year, with ratios to the previous December: \(r_{tot} = w\,r_{imp} + (1 - w)\,r_{dom}\). Subtracting \(r_{dom}\): \(r_{tot} - r_{dom} = w\,(r_{imp} - r_{dom})\), i.e. \(y = w\,x\). We estimate \(w\) for each year by least squares without a constant on its 12 months.</p>"""),
  (r"""<p>Hypothetically three months: \(x\) = 0.010, 0.020, 0.030 and \(y\) = 0.0026, 0.0050, 0.0076. Compute \(\hat w\) (in %).</p>""",
   r"""<p>\(\hat w = \sum xy / \sum x^2 = (0.000026 + 0.0001 + 0.000228)/(0.0001 + 0.0004 + 0.0009) = 0.000354/0.0014 = 0.2529\): 25.3 %.</p>"""),
  (r"""<p>Why no constant in the regression? How do we know the method works?</p>""",
   r"""<p>The exact relation \(y = wx\) has no intercept; a constant would only absorb rounding noise and bias \(w\). Check: for 2016–2026, where the BFS publishes the weights, the recovered ones differ by less than 0.04 pp (rounding of the published indices).</p>"""),
  (r"""<p>Then the block imported excl. oil is built as \(r_{imp\_xoil} = (w_{imp}r_{imp} - w_{oil}r_{oil})/(w_{imp} - w_{oil})\). With \(w_{imp} = 25.3\), \(w_{oil} = 2.5\), \(r_{imp} = 1.010\), \(r_{oil} = 1.050\), compute it and interpret.</p>""",
   r"""<p>\((25.3 \times 1.010 - 2.5 \times 1.050)/22.8 = (25.553 - 2.625)/22.8 = 1.0056\): imported goods excl. oil rose by 0.56 % since December, less than imported goods as a whole (1.0 %), because oil rose by 5 %.</p>"""),
  (r"""<p>Which assumption does this construction make, and why are ratios to the previous December used rather than index levels?</p>""",
   r"""<p>All oil products are imported and all rents are domestic, so oil can be removed from imported and rents from domestic. Ratios: the CPI is a chain index re-weighted every December; the weighted-average identity holds within a year with that year's weights, not for levels across years. The years are then chained back with the December ratios and rebased to Dec 2025 = 100.</p>"""),
])

E("Data and seasonality", "seasonal_test(): testing for seasonality",
  "Consider our seasonality test (R/functions_seasonal.R), run in 03, section 3.1.",
  "R/functions_seasonal.R", "seasonal_test <- function", "data.frame(f_stat = round", 1, [
  (r"""<p>Explain the objective of the function. Write the regression and H0.</p>""",
   r"""<p>It tests whether mean quarter-on-quarter inflation differs by quarter. \(\pi^{qoq}_t = c + \gamma_2 Q2_t + \gamma_3 Q3_t + \gamma_4 Q4_t + u_t\) (dummies <code>q2</code>, <code>q3</code>, <code>q4</code> built from <code>quarter_of(date)</code>, Q1 is the reference). H0: \(\gamma_2 = \gamma_3 = \gamma_4 = 0\), F-test.</p>"""),
  (r"""<p>On 2000Q1–2026Q3 there are 107 observations. What are the degrees of freedom of the F statistic? 5 % critical value ≈ 2.69.</p>""",
   r"""<p>Numerator: 3 restrictions; denominator: \(107 - 4 = 103\) (4 estimated coefficients). \(F(3, 103)\).</p>"""),
  (r"""<p>Imported goods: \(R^2 = 0.67\). Compute the F statistic from \(R^2\) and conclude.</p>""",
   r"""<p>\(F = \frac{R^2/3}{(1 - R^2)/103} = \frac{0.2233}{0.0032} = 69.7\), far above 2.69: strong seasonality; quarters explain two thirds of q-o-q imported inflation (January and July sales).</p>"""),
  (r"""<p>How do you read <code>pf(f_stat, 3, n - 4, lower.tail = FALSE)</code>? Why can the F statistic be computed from \(R^2\) alone?</p>""",
   r"""<p>The p-value: probability that an \(F(3, 103)\) variable exceeds the observed statistic, the upper tail of the F distribution. Under H0 the restricted model is a constant only, whose residual sum of squares is the total sum of squares; so \(F = \frac{(TSS - RSS)/3}{RSS/(n-4)} = \frac{R^2/3}{(1-R^2)/(n-4)}\). It equals the F statistic printed by <code>summary(fit)</code>.</p>"""),
  (r"""<p>Rents: p = 0.59. Oil: p = 0.01 with \(R^2 = 0.10\). What did we conclude, and what did X-13 do with each?</p>""",
   r"""<p>Rents: no seasonality; X-13 also finds none and leaves the series unadjusted. Oil: statistically significant but small (10 % of the variance); X-13 removes a small seasonal component, and the volatility barely changes (sd 6.54 → 6.17), because it comes from crude prices, not seasonality.</p>"""),
])
