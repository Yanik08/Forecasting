# Extra questions and mock exams for the pages on our own functions (R/):
#   quiz/functions_quiz.html and quiz/functions_mock_exams.html
# They cover the functions of R/ that questions.py and exams.py do not cover.
# Same format as questions.py (Q) and exams.py (E).

QS_EXTRA = []
EXAMS_EXTRA = []


def Q(sec, file, start, end, plus, title, q, a):
    QS_EXTRA.append(dict(sec=sec, file=file, start=start, end=end, plus=plus, title=title, q=q, a=a))


def E(sec, title, intro, file, start, end, plus, parts):
    EXAMS_EXTRA.append(dict(sec=sec, title=title, intro=intro, file=file, start=start, end=end,
                            plus=plus, parts=parts))


# Quiz questions ------------------------------------------------------------

Q("functions_data.R", "R/functions_data.R", "# Year, month and quarter of a date", "lag_k <- function", 0,
  "Small helpers: dates and lag_k()",
  r"""<p>For the date 2026-08-15, what do <code>month_of()</code>, <code>quarter_of()</code> and <code>quarter_start()</code> return? What does <code>lag_k(c(1, 2, 3, 4), 2)</code> return, and why do we not use R's <code>lag()</code>?</p>""",
  r"""<p><code>month_of()</code> = 8; <code>quarter_of()</code> = \((8 - 1) \%/\% 3 + 1 = 3\) (<code>%/%</code> is integer division); <code>quarter_start()</code> = first month of the quarter, \(3 \times 3 - 2 = 7\): 2026-07-01. This dates every quarter by its first month, as in all our files.</p>
<p><code>lag_k(c(1, 2, 3, 4), 2)</code> = <code>NA NA 1 2</code>: the value two periods earlier, same length as the input. R's <code>stats::lag()</code> on a plain vector does not shift the values (it only changes the time attributes of a <code>ts</code> object), so it would silently give the series itself.</p>""")

Q("functions_data.R", "R/functions_data.R", "# Save a table as CSV", 'if ("date" %in% names(data))', 2,
  "write_data() and read_data()",
  r"""<p>Why are numbers written with <code>sprintf("%.17g", ...)</code>? Why is a column of class <code>Date</code> left out of this conversion?</p>""",
  r"""<p><code>write.csv()</code> writes numbers with 15 significant digits, so a number read back can differ from the original in its last digit (e.g. \(0.1 + 0.2\) is written "0.3", and the value read back is not equal to it). 17 significant digits are enough to reproduce any double exactly, so 03–06 read exactly the numbers that 02 computed.</p>
<p>A <code>Date</code> is stored as a double (days since 1970-01-01). Without <code>!inherits(..., "Date")</code>, dates would be written as numbers like 20454 instead of "2026-01-01". <code>read_data()</code> turns the column <code>date</code> back into a <code>Date</code>.</p>""")

Q("functions_data.R", "R/functions_data.R", "snb_url <- function", "if (!is.null(dim_sel))", 2,
  "snb_url()",
  r"""<p>What does <code>snb_url()</code> return? Build the URL of <code>snb_url("devkum", "1990-01", "D0(M0),D1(EUR1,USD1)")</code>. Why must <code>from</code> always be given?</p>""",
  r"""<p>It only builds a download link (a character string); the download itself is done by <code>download_raw()</code>.</p>
<p><code>https://data.snb.ch/api/cube/devkum/data/csv/en?fromDate=1990-01&amp;dimSel=D0(M0),D1(EUR1,USD1)</code>: monthly averages (M0) of CHF per EUR and per USD.</p>
<p>Without <code>fromDate</code> some SNB cubes return only the last 13 months. With <code>dim_sel = NULL</code> the whole cube is downloaded.</p>""")

Q("functions_data.R", "R/functions_data.R", "# SNB CSV files:", "read_snb <- function", 0,
  "read_snb()",
  r"""<p>Why <code>skip = 2</code> and <code>sep = ";"</code> in <code>read_snb()</code>? What about the blank line?</p>""",
  r"""<p>SNB CSV files start with two metadata lines (cube id, publication date), then a blank line, then the header and the values, separated by ";". <code>skip = 2</code> drops the metadata; <code>read.csv()</code> skips blank lines by default (<code>blank.lines.skip = TRUE</code>), so the header is read correctly. The result has the columns <code>Date</code>, the dimensions (<code>D0</code>, <code>D1</code>) and <code>Value</code>.</p>""")

Q("functions_data.R", "R/functions_data.R", "read_seco_q <- function", "value   = as.numeric(body[, j])))", 3,
  "read_seco_q()",
  r"""<p>Explain how this function reads the SECO GDP workbook. Why <code>skip = 10</code> and <code>col_names = FALSE</code>, why <code>unlist(x[1, ])</code>, and what does the loop over <code>j</code> do?</p>""",
  r"""<ul>
<li><code>skip = 10</code>: the first rows are titles; the first row read holds the ESA codes (B1GQ = GDP, ...) above the level columns. <code>col_names = FALSE</code> because this row is not a proper header.</li>
<li><code>x[1, ]</code> is a one-row data frame whose columns have different types; <code>unlist()</code> turns it into a vector first (<code>as.character()</code> on the data frame directly gives wrong strings).</li>
<li><code>body</code> keeps the rows whose first cell is a 4-digit year: data rows only.</li>
<li>The loop goes through the columns from the 3rd (after year and quarter). A column without code is a q-o-q growth rate and is skipped (<code>next</code>); for each level column one data frame (date, concept, year, quarter, code, value) is added with <code>rbind()</code>. The date is the first month of the quarter, \(3 \times quarter - 2\).</li>
</ul>
<p>GDP is loaded and cleaned but not used by the models (03–06).</p>""")

Q("functions_data.R", "R/functions_data.R", "read_cpi_weights <- function", "item[i] <- names_i[!is.na(names_i)][1]", 1,
  "read_cpi_weights(): headers and item names",
  r"""<p>Why are all columns read as text? What does the helper <code>column()</code> return? How is the item name found?</p>""",
  r"""<p>Columns mix numbers, labels and footnotes; reading everything as text (<code>col_types = "text"</code>) avoids <code>readxl</code> guessing one type per column and losing values. We convert with <code>as.numeric()</code> ourselves; "…" (not available) becomes <code>NA</code>.</p>
<p><code>column(names)</code>: position of the first header that is one of <code>names</code> (the BFS uses different header names across sheets), <code>NA</code> if none. A function defined inside a function sees <code>header</code>.</p>
<p>Item name: the German name sits in a different column depending on the item's level, between the first German-name column and the French-name column. The loop takes, for each row, the first non-empty cell in that range.</p>""")

Q("functions_data.R", "R/functions_data.R", "# One block of rows per weight column and year", "rownames(out) <- NULL", 1,
  "read_cpi_weights(): one row per item and year",
  r"""<p>Explain the loop. Which years does the column "2000/01" get, and which a column "Weight"? Why <code>unique()</code>?</p>""",
  r"""<p>The loop goes through the header. A header starting with a year ("2002", "2000/01") gives that year; "Weight" or "Gewichte / Poids" (baskets up to 1993) gives the basket year; any other column is not a weight and is skipped. "2000/01" covers two years: 2000 and 2001. For each year, the items get that column as <code>weight</code> and are stacked with <code>rbind()</code>: one row per item and year.</p>
<p>Then: drop footnotes (no position number) and empty years (no weight); <code>unique()</code> because the total and main groups are repeated above the special aggregates, so they would appear twice and be counted twice in 02.</p>""")

Q("functions_data.R", "R/functions_data.R", "# From one row per date and series (long)", "out[[s]] <- value[rows][match(dates, date[rows])]", 3,
  "to_wide()",
  r"""<p>What does <code>to_wide()</code> return for dates (Jan, Jan, Feb), series ("A", "B", "A") and values (1, 2, 3)? What does <code>match()</code> do here?</p>""",
  r"""<p>One row per date, one column per series:</p>
<table><tr><th>date</th><th>A</th><th>B</th></tr><tr><td>Jan</td><td>1</td><td>2</td></tr><tr><td>Feb</td><td>3</td><td>NA</td></tr></table>
<p>For series \(s\), <code>match(dates, date[rows])</code> gives for each date of the output the position of that date among the rows of \(s\) (<code>NA</code> if \(s\) has no value then), so the values are placed in the right rows. Used in 02 for the CPI codes, the policy rates, the exchange rates, the HICP and GDP.</p>""")

Q("functions_models.R", "R/functions_models.R", "ecm_formula <- function", "as.formula(terms)", 1,
  "ecm_formula()",
  r"""<p>What does <code>ecm_formula(2)</code> return? Where is it used, and why is it not used by <code>fit_ecm()</code>?</p>""",
  r"""<p><code>d_oil ~ ect_l1 + d_brent + d_usd + d_oil_l1 + d_brent_l1 + d_usd_l1 + d_oil_l2 + d_brent_l2 + d_usd_l2</code>: the error-correction term, the current changes of the drivers, and L lags of the three differences. <code>paste0()</code> builds the text, <code>as.formula()</code> turns it into a formula for <code>lm()</code>.</p>
<p>It is used in 03 (section 6) to compare ECMs with 0 to 4 lags on the same sample. <code>fit_ecm()</code> has the chosen specification (one lag) written out, because <code>ecm_forecast()</code> must know exactly which terms exist to iterate the forecast.</p>""")

Q("functions_evaluation.R", "R/functions_evaluation.R", "# Jarque-Bera test of normality", "c(stat = JB, p = pchisq(JB", 1,
  "jarque_bera()",
  r"""<p>Write the statistic. Hypothetically \(n = 106\) residuals with skewness 0.58 and kurtosis 3.5: compute JB and conclude (\(\chi^2_{0.95}(2) = 5.99\)).</p>""",
  r"""\[S = \frac{\frac1n\sum (x-\bar x)^3}{\big(\frac1n\sum (x-\bar x)^2\big)^{3/2}},\quad K = \frac{\frac1n\sum (x-\bar x)^4}{\big(\frac1n\sum (x-\bar x)^2\big)^{2}},\quad JB = n\Big(\frac{S^2}{6} + \frac{(K-3)^2}{24}\Big) \sim \chi^2(2)\]
<p>\(JB = 106\,(0.3364/6 + 0.25/24) = 106 \times 0.0665 = 7.05 &gt; 5.99\): normality rejected at 5 % (p = 0.029). Used in 03 (effect of the outlier dummies) and 04 (residual checks).</p>""")

Q("functions_evaluation.R", "R/functions_evaluation.R", "# Granger causality:", "c(stat = F, p = pf(F, L, df", 1,
  "granger_test()",
  r"""<p>Why <code>rows &lt;- (L + 1):n</code>? Why must both regressions use the same rows? What are the degrees of freedom?</p>""",
  r"""<p>With \(L\) lags the first \(L\) observations have no complete set of lags, so the regressions start at observation \(L+1\). The loop fills column \(i\) of <code>Ly</code> and <code>Lx</code> with the values \(i\) periods earlier.</p>
<p>The F-test compares the residual sums of squares of the two models; this only works if they are estimated on the same observations. Degrees of freedom: \(L\) restrictions (the \(b_i\)) and \(n - L - (2L + 1)\) in the denominator, i.e. the number of rows minus the \(2L+1\) coefficients of the unrestricted model (<code>df</code> in the code). In 03: \(L = 4\), p = 0.33 (Brent) and 0.26 (USD), no feedback from Swiss oil prices.</p>""")



# Mock exams ----------------------------------------------------------------
# Same level and format as the professor's mock exam (about 15 minutes each):
# a) objective and loops, b) a simple count, c) a small table to read or fill,
# d) "does the code need to be modified if ...", e) one short calculation.

def T(head, *rows):
    h = "".join(f"<th>{c}</th>" for c in head)
    r = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f"<table><tr>{h}</tr>{r}</table>"


# functions_data.R ------------------------------------------------------------

E("functions_data.R", "Downloading the raw data",
  "Consider the following homemade download functions (R/functions_data.R), used by scripts/01_load_data.R.",
  "R/functions_data.R", "raw <- function(file)", 'if (link$rel == "master") return(link$href)', 2, [
  (r"""<p>Explain the objective of these functions. How do they make our results reproducible?</p>""",
   r"""<p><code>raw()</code> gives the path in <code>data/raw/</code>, <code>needs_download()</code> decides whether to download, <code>download_raw()</code> downloads the file unchanged and records file, source, URL and date in <code>download_log.csv</code>, <code>bfs_latest()</code> finds the newest BFS file. The raw files stay in the project and are never edited, and the log documents which release we used.</p>"""),
  (r"""<p>Fill in the value of <code>needs_download(file)</code>:</p>""" +
   T(["refresh_raw", "file exists", "needs_download"], ["FALSE", "yes", "?"], ["FALSE", "no", "?"],
     ["TRUE", "yes", "?"], ["TRUE", "no", "?"]) +
   r"""<p>How many files does a normal run of <code>main.R</code> download?</p>""",
   r"""<p>FALSE, TRUE, TRUE, TRUE (<code>refresh_raw || !file.exists(...)</code>). A normal run (<code>refresh_raw = FALSE</code>, all files present) downloads none.</p>"""),
  (r"""<p>The log has 12 rows and we download <code>eia_brent_RBRTEm.xls</code> again. How many rows does the log have afterwards? What does <code>rbind(log[log$file != basename(dest), ], entry)</code> do?</p>""",
   r"""<p>Still 12. It keeps the rows of all other files and appends the new entry: the old Brent row is replaced by one with the new date.</p>"""),
  (r"""<p>We want to add a new SNB series. Does the code in <code>R/functions_data.R</code> need to be modified? And if the download breaks halfway, what does <code>try()</code> return, and why is <code>unlink(dest)</code> needed?</p>""",
   r"""<p>No: we only add a call <code>download_raw(snb_url(...), raw("..."), "SNB")</code> in 01. <code>try()</code> returns an object of class <code>"try-error"</code> instead of stopping; <code>unlink()</code> then deletes the half-written file before we stop; otherwise it would exist, would not be downloaded again, and a truncated file would be read.</p>"""),
  (r"""<p>Write the URL returned by <code>snb_url("devkum", "1990-01", "D0(M0),D1(USD1)")</code>.</p>""",
   r"""<p><code>https://data.snb.ch/api/cube/devkum/data/csv/en?fromDate=1990-01&amp;dimSel=D0(M0),D1(USD1)</code></p>"""),
  ])

E("functions_data.R", "percent() and to_quarterly()",
  "Consider the following two homemade cleaning functions (R/functions_data.R).",
  "R/functions_data.R", "# Rates are mostly text like", "out[!is.na(out$value), ]", 1, [
  (r"""<p>Explain the objective of <code>percent()</code> and <code>to_quarterly()</code> and the role of their loops. Where are they used?</p>""",
   r"""<p><code>percent()</code> turns the BWO reference rates (text like "1,25 %", or numbers stored by Excel like 0.0125) into numbers in percent (01); the loop treats each value according to whether it contains "%". <code>to_quarterly()</code> turns a monthly series into quarterly averages, complete quarters only (02); the loop goes through the quarters and averages the months of each.</p>"""),
  (r"""<p>A monthly series runs from January to August 2026. How many quarterly values does <code>to_quarterly()</code> return, and why?</p>""",
   r"""<p>2: Q1 and Q2. Q3 has only 2 months (<code>sum(in_quarter)</code> = 2), its value stays <code>NA</code> and the row is dropped, otherwise an incomplete quarter would be treated as a full one.</p>"""),
  (r"""<p>Fill in the output of <code>percent()</code>:</p>""" +
   T(["x", "percent(x)"], ['"1,25 %"', "?"], ['"3,5 %"', "?"], ['"0.02"', "?"], ['"0.0275"', "?"]),
   r"""<p>1.25, 3.50, 2.00, 2.75. Text with "%": <code>gsub()</code> keeps digits, comma, point and minus, then the comma becomes a point; plain numbers are multiplied by 100 (checked in R).</p>"""),
  (r"""<p>Suppose a new release writes the rate as "1.25 %" (decimal point). Does the code need to be modified?</p>""",
   r"""<p>No: the first <code>gsub()</code> keeps the point, the second one has no comma to replace, and <code>as.numeric("1.25")</code> = 1.25 (checked in R). It would break with a thousands separator, e.g. "1,000.5 %", which does not occur for interest rates.</p>"""),
  (r"""<p>The reference rate is 1.50 % in July and 1.25 % in August and September. Compute the quarterly value.</p>""",
   r"""<p>(1.50 + 1.25 + 1.25)/3 = 1.333 %. With averages the cut is spread over two quarters (−0.167 in Q3, −0.083 in Q4), as for the quarterly average CPI.</p>"""),
  ])

E("functions_data.R", "read_cpi_weights()",
  "Consider the following homemade function (R/functions_data.R). It reads one sheet (one basket) of the BFS workbook of CPI weights.",
  "R/functions_data.R", "read_cpi_weights <- function", "rownames(out) <- NULL", 1, [
  (r"""<p>Explain the objective of the function and the role of the loop over <code>seq_along(header)</code>.</p>""",
   r"""<p>It returns a long table with one row per item and year (basket, year, code, pos_no, level, item, weight). The loop goes through the columns: a column whose header is a year (or "Weight" for the old baskets) is a weight column; for each of its years the items get that column as <code>weight</code> and are stacked with <code>rbind()</code>. Other columns are skipped with <code>next</code>.</p>"""),
  (r"""<p>A sheet has the weight columns "2000/01", "2002" and "2003". An item has a weight in all three. How many rows does it get?</p>""",
   r"""<p>4: "2000/01" gives two years (2000 and 2001), the others one each.</p>"""),
  (r"""<p>Fill in which year(s) are attached to each header:</p>""" +
   T(["sheet", "weight header", "years"], ["LIK1993", '"Weight"', "?"], ["LIK2000", '"2000/01"', "?"],
     ["LIK2000", '"2003"', "?"]),
   r"""<p>1993 (the basket year, since "Weight" does not start with a year); 2000 and 2001; 2003.</p>"""),
  (r"""<p>The BFS adds a sheet "LIK2025" with columns "2025" and "2026". Does the code need to be modified?</p>""",
   r"""<p>No: the basket is read from the sheet name and the columns starting with a year are found by <code>grepl("^(19|20)[0-9]{2}", h)</code>. 01 reads every sheet of the workbook in a loop (<code>readxl::excel_sheets()</code>), so the new sheet is read automatically.</p>"""),
  (r"""<p>Why <code>unique()</code> at the end? What would go wrong without it?</p>""",
   r"""<p>The total and main groups appear twice in a sheet (again above the special aggregates). Without <code>unique()</code> these items would have two rows per year and the sums or merges in 02 would count them twice.</p>"""),
  ])


# functions_seasonal.R --------------------------------------------------------

E("functions_seasonal.R", "seasonal_test() and x13_adjust()",
  "Consider the following homemade functions (R/functions_seasonal.R). The test is used in 03, the adjustment for every block in fit_blocks().",
  "R/functions_seasonal.R", "seasonal_test <- function", "list(model = m", 3, [
  (r"""<p>Explain the objective of the two functions. Write the regression and the null hypothesis of <code>seasonal_test()</code>.</p>""",
   r"""<p><code>seasonal_test()</code>: \(\pi^{qoq}_t = c + \gamma_2 Q2_t + \gamma_3 Q3_t + \gamma_4 Q4_t + u_t\), H0: \(\gamma_2 = \gamma_3 = \gamma_4 = 0\) (same mean in every quarter), F-test. <code>x13_adjust()</code>: X-13 (log, SEATS) on one index; returns the adjusted series <code>sa</code> and the seasonal component for the next \(h\) quarters <code>sf_fc</code>, both on the \(100\log\) scale.</p>"""),
  (r"""<p>On 2000Q1–2026Q3 there are 107 quarters. What are the degrees of freedom of the F-test?</p>""",
   r"""<p>3 restrictions and \(107 - 4 = 103\) (4 coefficients): \(F(3, 103)\), 5 % critical value about 2.69.</p>"""),
  (r"""<p>Our results:</p>""" +
   T(["block", "p-value", "R²"], ["rents", "0.59", "0.02"], ["oil products", "0.01", "0.10"],
     ["imported excl. oil", "0.00", "0.67"]) +
   r"""<p>Which blocks are seasonal? Which one is strongly seasonal, and why?</p>""",
   r"""<p>Rents: not seasonal. Oil: significant but small (10 % of the variance). Imported goods: strongly seasonal, the quarter explains two thirds of q-o-q inflation (January and July sales of clothing).</p>"""),
  (r"""<p>X-13 finds no seasonality in rents. Does the code need to be modified for this case?</p>""",
   r"""<p>No: <code>seasonal::series(model, "s10")</code> returns <code>NULL</code>, so the seasonal component is set to 0, <code>sa</code> equals the log level and <code>sf_fc</code> is 0.</p>"""),
  (r"""<p>An index is 105 and its seasonal factor <code>s10</code> is 0.99. Compute <code>sf</code>, the log level and <code>sa</code>.</p>""",
   r"""<p>\(sf = 100\ln 0.99 = -1.01\); \(y = 100\ln 105 = 465.40\); \(sa = 465.40 - (-1.01) = 466.41\). The quarter is seasonally low, so the adjusted series is higher.</p>"""),
  ])


# functions_models.R ----------------------------------------------------------

E("functions_models.R", "select_arima()",
  "Consider the following homemade functions (R/functions_models.R). select_arima() is called in 03, section 5, once per block, to choose its ARIMA model.",
  "R/functions_models.R", "arima_drift <- function", 'aic = aic, bic = bic, lb_p = lb[["p"]]))', 4, [
  (r"""<p>Explain the objective of the function and the role of the loops over <code>form</code>, <code>p</code> and <code>q</code>.</p>""",
   r"""<p>It estimates every candidate model of one block and stores AIC, BIC and the Ljung-Box p-value. Loop over the forms of the driver ("none", "lag1", "sum4", ...); for each form, over \(p = 0..3\) and \(q = 0..2\): an ARIMA(p,1,q) with drift, the block's dummies and the driver. One row of <code>results</code> per model.</p>"""),
  (r"""<p>How many models are estimated for rents, which has 4 driver forms ("none", "lag1", "lag2", "lag4")? And for all blocks, with 2 forms for imported and 5 for domestic goods?</p>""",
   r"""<p>Per form \(4 \times 3 = 12\). Rents: \(4 \times 12 = 48\). All: \((4 + 2 + 5) \times 12 = 132\) (fewer rows if a model fails: <code>try()</code> catches the error and <code>next</code> skips it).</p>"""),
  (r"""<p>Hypothetical results for rents (driver lag2):</p>""" +
   T(["model", "AIC", "BIC", "Ljung-Box p"], ["ARIMA(3,1,0)", "−79.4", "−58.1", "0.88"],
     ["ARIMA(3,1,2)", "−81.0", "−54.4", "0.91"], ["ARIMA(2,1,1)", "−80.5", "−59.2", "0.03"],
     ["ARIMA(1,1,0)", "−62.0", "−49.9", "0.01"]) +
   r"""<p>Which model is selected by AIC, by BIC, and by our rule (Ljung-Box p ≥ 0.05, then lowest BIC)? Why do AIC and BIC differ?</p>""",
   r"""<p>AIC: ARIMA(3,1,2). BIC: ARIMA(2,1,1). Our rule: ARIMA(3,1,0) (ARIMA(2,1,1) has autocorrelated residuals). BIC penalises each parameter by \(\ln n = \ln 106 = 4.66\) instead of 2, so it prefers smaller models.</p>"""),
  (r"""<p>What does \(d = 1\) mean in <code>arima_drift()</code>? Would the code need to be modified to estimate the same model on <code>diff(y)</code> with \(d = 0\)? Would this change the estimates and/or the number of observations?</p>""",
   r"""<p>\(d = 1\): the model is for \(\Delta y\), quarterly inflation. With <code>diff(y)</code> and \(d = 0\) the code must change: the drift becomes the constant (<code>include.mean</code>), the dummies enter as \(D_t\) and the driver as its changes, instead of levels. The estimates would be the same and the number of observations too: 106 in both cases (107 levels, one lost by differencing).</p>"""),
  (r"""<p>The rent model has 7 coefficients, log-likelihood 47.717 and \(n = 106\). With \(k = 7 + 1\), compute AIC and AICc \(= AIC + \frac{2k(k+1)}{n-k-1}\). Why +1?</p>""",
   r"""<p>\(AIC = -2(47.717) + 2 \times 8 = -79.43\); \(AICc = -79.43 + \frac{2 \cdot 8 \cdot 9}{97} = -79.43 + 1.48 = -77.95\). +1 for the variance of the shocks \(\sigma^2\). With \(n = 106\) the correction is small, so AICc selects like AIC here.</p>"""),
  ])

E("functions_models.R", "make_xreg()",
  "Consider the following homemade function (R/functions_models.R). It builds the regressors of one candidate model in select_arima().",
  "R/functions_models.R", "make_xreg <- function", "ncol(X) == 0", 2, [
  (r"""<p>Explain the objective of the function. Why are only lagged values of the driver used?</p>""",
   r"""<p>It returns the regressor matrix: the block's dummies and the driver in the requested form (lags or sum of lags), or <code>NULL</code> if there is none. Only lags, so the driver is known at the forecast origin for the first quarters.</p>"""),
  (r"""<p>How many columns does <code>make_xreg()</code> return for: imported goods (2 dummies, "lag1"); domestic goods (1 dummy, "sum4"); a block without dummies, "none"?</p>""",
   r"""<p>3; 2 (the 4 lags summed into one column); <code>NULL</code> (0 columns).</p>"""),
  (r"""<p>Fill in:</p>""" +
   T(["form", "k", "columns added"], ['"none"', "?", "?"], ['"lag2"', "?", "?"], ['"sum4"', "?", "?"]),
   r"""<p>"none": not computed, nothing added. "lag2": 2, <code>x_l1</code>, <code>x_l2</code>. "sum4": 4, one column <code>driver_sum</code> = <code>x_l1 + ... + x_l4</code>.</p>"""),
  (r"""<p>We want to test 12 lags, "lag12". Does the code need to be modified?</p>""",
   r"""<p>Not this function: <code>substring(form, 4)</code> takes everything from the 4th character, "12". But <code>load_quarterly()</code> must create the columns <code>_l5</code> to <code>_l12</code> (it builds 4 lags, <code>for (k in 1:4)</code>); otherwise <code>data[, ...]</code> stops with "undefined columns selected".</p>"""),
  (r"""<p>With "sum4", the change of <code>driver_sum</code> is \(x_{t-1} - x_{t-5}\). The euro-area HICP (100 × log) is 120.0 in \(t-1\) and 117.9 in \(t-5\). With \(b = 0.0553\), compute the effect on domestic inflation.</p>""",
   r"""<p>Change = 2.1 (y-y euro-area inflation 2.1 %). Effect \(0.0553 \times 2.1 = 0.116\) pp per quarter, about 0.46 pp per year.</p>"""),
  ])

E("functions_models.R", "fit_arima(): the dummies",
  "Consider the first part of the following homemade function (R/functions_models.R), which estimates each ARIMA block.",
  "R/functions_models.R", "fit_arima <- function", "colnames(dummy_growth)[ncol(dummy_growth)] <- name", 2, [
  (r"""<p>Explain the objective of the loop over <code>names(spec$dummies)</code>. What goes into <code>xreg</code>, and what into <code>dummy_growth</code>?</p>""",
   r"""<p>For each dummy it builds \(D_t\) = 1 inside its period, 0 outside. <code>xreg</code> gets <code>cumsum(D)</code> (levels; <code>arima()</code> differences it into \(D_t\)); <code>dummy_growth</code> keeps \(D_t\) for the forecast functions.</p>"""),
  (r"""<p>The strong-franc dummy covers 2009Q1–2016Q4. How many quarters have \(D = 1\)? At the evaluation origin 2012Q4? And <code>outlier_2023q1</code> at that origin?</p>""",
   r"""<p>32; 16 (2009Q1–2012Q4); 0, so <code>if (sum(D) == 0) next</code> skips the dummy (a column of zeros cannot be estimated).</p>"""),
  (r"""<p>Fill in for the impulse dummy <code>outlier_2011q4</code>:</p>""" +
   T(["quarter", "D", "cumsum(D)"], ["2011Q2", "?", "?"], ["2011Q3", "?", "?"], ["2011Q4", "?", "?"],
     ["2012Q1", "?", "?"]) +
   r"""<p>What does the dummy do to inflation and to the price level?</p>""",
   r"""<p>D = 0, 0, 1, 0; cumsum = 0, 0, 1, 1. Inflation is shifted in 2011Q4 only; the level is shifted permanently (a level shift).</p>"""),
  (r"""<p>We want to add an impulse dummy for rents in 2008Q4. Does the code need to be modified?</p>""",
   r"""<p>No: only <code>arima_specs</code> in <code>R/setup.R</code>: add <code>outlier_2008q4 = c(from = "2008-10-01", to = "2008-10-01")</code>. The loop handles any number of dummies.</p>"""),
  (r"""<p>Imported goods: drift 0.008, strong_franc −0.429, outlier_2011q4 −2.00. Ignoring the AR part and the driver, compute mean quarterly inflation in 2010Q2, 2011Q4 and 2018Q1.</p>""",
   r"""<p>2010Q2: \(0.008 - 0.429 = -0.421\) %. 2011Q4: \(0.008 - 0.429 - 2.00 = -2.421\) %. 2018Q1: 0.008 %. In the forecast all dummies are 0.</p>"""),
  ])

E("functions_models.R", "driver_future()",
  "Consider the following homemade function (R/functions_models.R). It gives the lagged levels of the driver over the forecast horizon.",
  "R/functions_models.R", "driver_future <- function", "colnames(out) <- colnames(fit$driver_levels)", 2, [
  (r"""<p>Explain the objective of the function and the role of the loops over <code>j</code> and <code>k</code>.</p>""",
   r"""<p>For each forecast quarter \(j = 1..h\) and each lag \(k = 1..K\) it gives \(x_{T+j-k}\): observed if \(T+j-k \le T\), otherwise held at \(x_T\) ("level") or \(x_T + g\,(idx-n)\) ("mean"). With <code>driver_sum</code> the lags are summed.</p>"""),
  (r"""<p>Rents: \(K = 2\), \(h = 12\). What is the size of <code>out</code>? How many of its entries are observed values?</p>""",
   r"""<p>12 × 2. Observed when \(j \le k\): (1,1), (1,2), (2,2), so 3 entries.</p>"""),
  (r"""<p>Rents, path "level", \(x_{T-1} = 1.50\), \(x_T = 1.25\). Fill in:</p>""" +
   T(["j", "k = 1", "k = 2"], ["1", "?", "?"], ["2", "?", "?"], ["3", "?", "?"]),
   r"""<p>j = 1: 1.25, 1.50; j = 2: 1.25, 1.25; j = 3: 1.25, 1.25.</p>"""),
  (r"""<p>Would the code need to be modified to use path "mean" for the mortgage rate? Would it be a good idea?</p>""",
   r"""<p>No code change, only <code>driver_path = "mean"</code> in <code>R/setup.R</code>. Not a good idea: the rate fell on average since 2000, so it would keep falling over the horizon. For a rate, no change is the natural forecast; "mean" is for price indices.</p>"""),
  (r"""<p>With \(b_1 = 0.972\), \(b_2 = 0.719\) and the table of c) (\(x_{T-2} = 1.50\)), compute the driver contribution \(b_1 \Delta x_{T+j-1} + b_2 \Delta x_{T+j-2}\) for \(h = 1, 2, 3\).</p>""",
   r"""<p>\(h=1\): \(0.972(1.25-1.50) + 0.719(0) = -0.243\) pp. \(h=2\): \(0.719(-0.25) = -0.180\) pp. \(h=3\): 0.</p>"""),
  ])

E("functions_models.R", "arima_coefs() and arima_newxreg()",
  "Consider the following homemade helper functions (R/functions_models.R). Both take a model estimated by fit_arima().",
  "R/functions_models.R", "arima_coefs <- function", "out <- cbind(out, driver_future(fit, h))", 2, [
  (r"""<p>Explain the objective of each function.</p>""",
   r"""<p><code>arima_newxreg()</code>: the regressors after the sample for <code>predict()</code> (drift continues, cumulated dummies stay at their last value, driver from <code>driver_future()</code>); used in the check of 04. <code>arima_coefs()</code>: the coefficients in our notation (\(a, m, \mu, \delta, \beta\)) for <code>arima_forecast()</code>. <code>driver_future()</code>, between the two, is the subject of another exam.</p>"""),
  (r"""<p>For the rent model ARIMA(3,1,0) with one dummy and <code>driver_lags = 2</code>, how many elements do <code>a</code>, <code>m</code>, <code>delta</code> and <code>beta</code> have?</p>""",
   r"""<p>3, 0, 1, 2.</p>"""),
  (r"""<p>Rents, \(n = 107\). Fill in the first two columns of <code>arima_newxreg(fit, 107, 3)</code>:</p>""" +
   T(["row", "drift", "outlier_2000q4"], ["1", "?", "?"], ["2", "?", "?"], ["3", "?", "?"]),
   r"""<p>drift 108, 109, 110; outlier 1, 1, 1 (<code>sum(D[, j])</code> = 1). Constant, so its change is 0: no new outlier.</p>"""),
  (r"""<p>Does the code need to be modified for the headline benchmark ARIMA(0,1,1) without dummies and driver?</p>""",
   r"""<p>No: <code>a</code>, <code>delta</code> and <code>beta</code> are empty (<code>numeric(0)</code>), <code>m</code> has one element, and <code>arima_newxreg()</code> returns only the drift (checked in R).</p>"""),
  (r"""<p>For this ARIMA(0,1,1): \(\mu = 0.12\), \(m_1 = -0.40\), last residual \(\hat\varepsilon_T = 0.30\). Compute forecast quarterly inflation at \(h = 1, 2\).</p>""",
   r"""<p>\(h=1\): \(0.12 - 0.40 \times 0.30 = 0.00\) %. \(h=2\): \(\mu = 0.12\) % (no known shock left).</p>"""),
  ])

E("functions_models.R", "fit_ecm()",
  "Consider the following homemade function (R/functions_models.R), the Engle-Granger estimation of the oil block.",
  "R/functions_models.R", "fit_ecm <- function", "oil = oil, brent = brent, usd = usd)", 1, [
  (r"""<p>Explain the objective of the function and its two steps.</p>""",
   r"""<p>Step 1: long-run relation in levels by OLS, \(oil_t = b_0 + b_1 brent_t + b_2 usd_t + \zeta t + z_t\); \(z_t\) is the deviation from equilibrium. Step 2: OLS on differences with \(z_{t-1}\), current \(\Delta brent\), \(\Delta usd\) and one lag of each change.</p>"""),
  (r"""<p>With 107 quarters, how many observations are used in each step? How many coefficients in each step?</p>""",
   r"""<p>Step 1: 107 obs, 4 coefficients. Step 2: 105 obs (one lost by differencing, one by the lag), 7 coefficients.</p>"""),
  (r"""<p>Our estimates:</p>""" +
   T(["term", "estimate"], ["brent (long run)", "0.424"], ["usd (long run)", "0.602"], ["trend (long run)", "0.411"],
     ["ect_l1", "−0.451"], ["d_brent", "0.299"]) +
   r"""<p>Interpret each. Which one must be negative for the model to make sense?</p>""",
   r"""<p>Long run: +1 % Brent → +0.42 % oil products; +1 % CHF/USD → +0.60 %; trend 0.41 % per quarter (taxes, margins). Short run: 0.30 % in the same quarter. <code>ect_l1</code> must be negative: if oil is above equilibrium it falls back (45 % of the gap closed per quarter).</p>"""),
  (r"""<p>We want two lags in the short-run equation. Does the code need to be modified?</p>""",
   r"""<p>Yes: <code>sr_data</code> must get the second lags (<code>lag_k(d_oil, 2)</code>, ...) and the <code>lm()</code> formula the three new terms; <code>ecm_forecast()</code> uses only one lag, so it must change too. <code>ecm_formula(L)</code> is only used for the lag choice in 03.</p>"""),
  (r"""<p>Compute the half-life of a deviation from equilibrium with \(\alpha = -0.451\).</p>""",
   r"""<p>\((1 - 0.451)^k = 0.5 \Rightarrow k = \ln 0.5 / \ln 0.549 = 1.16\) quarters.</p>"""),
  ])


# functions_forecast.R --------------------------------------------------------

E("functions_forecast.R", "arima_forecast()",
  "Consider the following homemade forecast function for the ARIMA blocks (R/functions_forecast.R).",
  "R/functions_forecast.R", "arima_forecast <- function", "y[n] + cumsum(dy)", 1, [
  (r"""<p>Explain the objective of the function and the role of the loop over <code>j</code>.</p>""",
   r"""<p>Optimal \(h\)-step forecast of an ARIMA(p,1,q) with drift, dummies and driver. \(x\) = inflation minus drift, dummy effects and driver contribution. The loop iterates the ARMA equation forward with future shocks = 0; then drift and driver are added back and inflation is cumulated to log levels.</p>"""),
  (r"""<p>\(n = 107\) levels, \(h = 12\). What is <code>m</code>, and how long are <code>x</code> and <code>e</code> after the zeros are appended?</p>""",
   r"""<p><code>m</code> = 106 (<code>diff(y)</code> has 106 values). Both have \(106 + 12 = 118\) values; the forecast of \(T+j\) is at position \(106 + j\).</p>"""),
  (r"""<p>Domestic goods, AR(1) with \(a = 0.44\), \(\mu = 0.022\), future driver contribution 0.119, \(x_T = 0.50\). Fill in:</p>""" +
   T(["h", "x̂", "Δŷ = x̂ + μ + driver"], ["1", "?", "?"], ["2", "?", "?"], ["3", "?", "?"]),
   r"""<p>x̂: 0.220, 0.097, 0.043. Δŷ: 0.361, 0.238, 0.184 % per quarter.</p>"""),
  (r"""<p>Does the code need to be modified for an ARIMA(0,1,1)? What is <code>e</code> for then?</p>""",
   r"""<p>No: <code>p</code> and <code>q</code> come from the fit and the inner loops run over <code>seq_len(p)</code> (empty for \(p = 0\)) and <code>seq_len(q)</code>. For the MA(1) the last residual gives \(\hat x_{T+1} = m_1\hat\varepsilon_T\). Checked in 04: same as <code>predict()</code>.</p>"""),
  (r"""<p>Towards which value does quarterly inflation converge in c)? In % per year?</p>""",
   r"""<p>\(a^h x_T \to 0\), so \(\mu + 0.119 = 0.141\) % per quarter, about 0.57 % per year.</p>"""),
  ])

E("functions_forecast.R", "ecm_forecast()",
  "Consider the following homemade forecast function for oil products (R/functions_forecast.R).",
  "R/functions_forecast.R", "ecm_forecast <- function", "usd_prev   <- usd_fc[j]", 2, [
  (r"""<p>Explain the objective of the function and the three equations in the loop.</p>""",
   r"""<p>Forecast of oil log levels: (1) short-run equation gives \(\Delta oil_{T+j}\); (2) \(oil_{T+j} = oil_{T+j-1} + \Delta oil_{T+j}\); (3) new gap \(z_{T+j}\) from the long-run relation. Then every "previous" value moves one quarter forward.</p>"""),
  (r"""<p>How many values at the origin \(T\) does the recursion need (the <code>_prev</code> variables)?</p>""",
   r"""<p>7: oil, gap, \(\Delta oil\), Brent, USD, \(\Delta brent\), \(\Delta usd\).</p>"""),
  (r"""<p>Brent and USD follow a random walk. Which terms are zero?</p>""" +
   T(["term", "h = 1", "h = 2"], ["Δbrent, Δusd (current)", "?", "?"], ["Δbrent, Δusd (lag 1)", "?", "?"]),
   r"""<p>Current: zero at \(h = 1\) and 2. Lag 1: observed \(\Delta brent_T\), \(\Delta usd_T\) at \(h = 1\), zero at \(h = 2\).</p>"""),
  (r"""<p>For the oil scenario of 06 (Brent +50 % from 2027Q1), does the code need to be modified?</p>""",
   r"""<p>No: 06 passes another <code>brent_fc</code> (random walk + 40.55 from 2027Q1). The function takes the driver paths as arguments.</p>"""),
  (r"""<p>\(z_T = 2.0\), \(\Delta oil_T = 1.5\), \(\Delta brent_T = 5.0\), \(\Delta usd_T = 0.5\); \(c = 0.355\), \(\alpha = -0.451\), \(\phi = 0.152\), \(\lambda_{b1} = 0.030\), \(\lambda_{s1} = -0.042\). Compute \(\widehat{\Delta oil}_{T+1}\).</p>""",
   r"""<p>\(0.355 - 0.902 + 0.228 + 0.150 - 0.021 = -0.19\) %: the error correction dominates.</p>"""),
  ])

E("functions_forecast.R", "yoy_forecast() and random_walk()",
  "Consider the following homemade functions (R/functions_forecast.R).",
  "R/functions_forecast.R", "random_walk <- function", "for (j in 1:h) out[j] <- y_all[n + j] - y_all[n + j - 4]", 1, [
  (r"""<p>Explain the objective of each function.</p>""",
   r"""<p><code>random_walk()</code>: vector with the last observed value repeated \(h\) times (no-change forecast of Brent and USD). <code>yoy_forecast()</code>: y-y inflation \(y_{T+h} - y_{T+h-4}\) over the horizon, the level four quarters earlier being observed or forecast.</p>"""),
  (r"""<p>For \(h = 12\), in how many quarters is the comparison level \(y_{T+h-4}\) observed?</p>""",
   r"""<p>4 (\(h = 1..4\)); from \(h = 5\) it is a forecast.</p>"""),
  (r"""<p>Observed \(y_{T-3..T}\) = 100.0, 100.3, 100.5, 100.6; forecasts \(\hat y_{T+1..T+5}\) = 100.9, 101.1, 101.3, 101.5, 101.8. Fill in:</p>""" +
   T(["h", "1", "2", "3", "4", "5"], ["y-y", "?", "?", "?", "?", "?"]),
   r"""<p>0.9, 0.8, 0.8, 0.9, 0.9.</p>"""),
  (r"""<p>Would the code need to be modified for monthly data?</p>""",
   r"""<p>Yes: 4 is the number of quarters in a year; with monthly data it must be 12.</p>"""),
  (r"""<p><code>aggregate_headline()</code> writes the same without a loop: <code>y[n + 1:h] - y[n + 1:h - 4]</code>. What does <code>n + 1:h - 4</code> give for \(n = 107\), \(h = 3\)?</p>""",
   r"""<p><code>:</code> comes first: \(107 + (1, 2, 3) - 4\) = 104, 105, 106, the positions <code>n + j - 4</code> of the loop.</p>"""),
  ])

E("functions_forecast.R", "aggregate_headline()",
  "Consider the following homemade function (R/functions_forecast.R). It aggregates the four block forecasts to headline CPI.",
  "R/functions_forecast.R", "aggregate_headline <- function", "y[n + 1:h] - y[n + 1:h - 4]", 1, [
  (r"""<p>Explain the objective of the loop over <code>j</code> and write the formula.</p>""",
   r"""<p>Headline level of each forecast quarter, chain-linked at Q4 of the previous year as the BFS does:</p>
\[P_t = P_{Q4} \cdot \frac{\sum_i w_i P^i_t / P^i_{Q4}}{\sum_i w_i}\]"""),
  (r"""<p>Forecast dates 2026Q4–2029Q3. For how many of them is the base Q4 observed?</p>""",
   r"""<p>1: 2026Q4 (base 2025Q4). From 2027Q1 on the base is 2026Q4 or later, a forecast (its position found by <code>which()</code>).</p>"""),
  (r"""<p>Two blocks, weights A = 60, B = 40. Base Q4: all indices 100. Fill in:</p>""" +
   T(["quarter", "A", "B", "headline"], ["next Q1", "101", "99.5", "?"], ["next Q4", "102", "101", "?"]),
   r"""<p>Q1: \(100 \times (60 \cdot 1.01 + 40 \cdot 0.995)/100 = 100.4\). Q4: \(100 \times (60 \cdot 1.02 + 40 \cdot 1.01)/100 = 101.6\).</p>"""),
  (r"""<p>Suppose the weights were given in per mille (summing to 1000). Does the code need to be modified?</p>""",
   r"""<p>No: the link is divided by <code>sum(w)</code>, so only relative weights matter.</p>"""),
  (r"""<p>A year before the Q4 of c), headline was 100. Compute y-y inflation (100 × log).</p>""",
   r"""<p>\(100 \ln(101.6/100) = 1.59\) %.</p>"""),
  ])

E("functions_forecast.R", "fit_blocks() and forecast_point()",
  "Consider the following homemade functions (R/functions_forecast.R). Together they give one complete forecast from an origin.",
  "R/functions_forecast.R", "fit_blocks <- function", "list(dates = fc_dates", 1, [
  (r"""<p>Explain the objective of each function and of the loop over the blocks.</p>""",
   r"""<p><code>fit_blocks()</code>: X-13 on each block, then the ECM on oil and <code>fit_arima()</code> on the other three. <code>forecast_point()</code>: forecast of each block, seasonal component added back, aggregation to headline y-y inflation. Used by 04, 05 and 06.</p>"""),
  (r"""<p>How many X-13 runs and ARIMA estimations in one call of <code>fit_blocks()</code>? In 05, with 55 origins?</p>""",
   r"""<p>4 X-13 and 3 ARIMA (plus 1 ECM). In 05: 220 X-13, 165 ARIMA, 55 ECM.</p>"""),
  (r"""<p>Fill in <code>fc_dates</code> for \(H = 12\):</p>""" +
   T(["last date of hist", "first forecast", "last forecast"], ["2026-07-01", "?", "?"], ["2012-10-01", "?", "?"]),
   r"""<p>2026-10-01 to 2029-07-01; 2013-01-01 to 2015-10-01. <code>length.out = H + 1</code> starts at the origin, <code>[-1]</code> drops it.</p>"""),
  (r"""<p>We want an 8-quarter forecast. Does the code need to be modified?</p>""",
   r"""<p>No: <code>H</code> is an argument; we change <code>fcst_horizon</code> in <code>R/setup.R</code>.</p>"""),
  (r"""<p>The adjusted oil forecast at \(h = 1\) is 461.30 and <code>sf_fc[1]</code> = −0.40. Compute the forecast log level and the index level.</p>""",
   r"""<p>\(461.30 - 0.40 = 460.90\); index \(e^{4.609} = 100.38\).</p>"""),
  ])


# functions_evaluation.R ------------------------------------------------------

E("functions_evaluation.R", "ljung_box() and weak_efficiency()",
  "Consider the following homemade test (R/functions_evaluation.R). Further down, weak_efficiency(e, h, lags = 4) uses it: for h = 1 on the errors e, for h > 1 it fits an MA(h-1) to e and calls ljung_box() on its residuals with h - 1 + lags lags and fitdf = h - 1.",
  "R/functions_evaluation.R", "ljung_box <- function", "c(stat = Q, p = pchisq(Q, df = m - fitdf", 1, [
  (r"""<p>Explain the objective of the functions and the role of the loop over <code>k</code>.</p>""",
   r"""<p><code>ljung_box()</code>: \(Q = T(T+2)\sum_{k=1}^m \hat\rho_k^2/(T-k)\), H0 no autocorrelation up to lag \(m\); the loop computes \(\hat\rho_k\). <code>weak_efficiency()</code>: \(h\)-step errors should be at most MA(\(h-1\)); fits an MA(\(h-1\)) and tests its residuals.</p>"""),
  (r"""<p>Give the degrees of freedom: residuals of ARIMA(3,1,0) with 8 lags (03); weak efficiency at \(h = 1\) and \(h = 4\) with <code>lags = 4</code>.</p>""",
   r"""<p>\(8 - 3 = 5\); \(h = 1\): 4; \(h = 4\): \(3 + 4 - 3 = 4\).</p>"""),
  (r"""<p>Our weak-efficiency results:</p>""" +
   T(["h", "1", "2", "3", "4"], ["p-value", "0.20", "0.34", "0.10", "0.02"]) +
   r"""<p>Conclude at 5 %.</p>""",
   r"""<p>Not rejected for \(h = 1..3\). Rejected at \(h = 4\): the errors are more autocorrelated than an MA(3); we under-predicted for many quarters in 2021–2023.</p>"""),
  (r"""<p>The error series contains an <code>NA</code>. Does the code need to be modified?</p>""",
   r"""<p>Yes: <code>mean(x)</code> and the sums would be <code>NA</code>. We would need <code>x &lt;- na.omit(x)</code>. In 05 the errors have no <code>NA</code>, so it is not needed.</p>"""),
  (r"""<p>\(T = 50\), \(\hat\rho_1 = 0.3\), \(\hat\rho_2 = 0.2\), \(m = 2\). Compute \(Q\) and conclude (\(\chi^2_{0.95}(2) = 5.99\)).</p>""",
   r"""<p>\(Q = 50 \cdot 52 (0.09/49 + 0.04/48) = 2600 \times 0.00267 = 6.94 &gt; 5.99\): rejected (p = 0.03).</p>"""),
  ])

E("functions_evaluation.R", "newey_west() and wald_hac()",
  "Consider the following homemade functions (R/functions_evaluation.R), used for the absolute standards in 05.",
  "R/functions_evaluation.R", "newey_west <- function", "c(stat = stat, p = pchisq", 1, [
  (r"""<p>Explain the objective of the functions. Why do we need HAC standard errors for \(h\)-step forecast errors?</p>""",
   r"""<p><code>newey_west()</code>: covariance of OLS coefficients robust to heteroskedasticity and autocorrelation. <code>wald_hac()</code>: Wald test of \(R\beta = r\) with it. \(h\)-step errors overlap, so they are MA(\(h-1\)): OLS standard errors would be too small.</p>"""),
  (r"""<p>For \(h = 4\): what is <code>lag</code> and what are the weights? And for \(h = 1\)?</p>""",
   r"""<p>lag = 3, weights 0.75, 0.50, 0.25. \(h = 1\): lag = 0, only heteroskedasticity-robust (White).</p>"""),
  (r"""<p>Our unbiasedness results (regression of the error on a constant):</p>""" +
   T(["h", "1", "2", "3", "4"], ["mean error", "−0.02", "−0.05", "−0.06", "−0.13"], ["p-value", "0.70", "0.63", "0.71", "0.60"]) +
   r"""<p>Conclude.</p>""",
   r"""<p>Not rejected at any horizon: the forecasts are unbiased. Slightly negative errors (we under-predicted a bit), but not significant.</p>"""),
  (r"""<p>Does the code need to be modified for the Mincer-Zarnowitz test (\(\alpha = 0\), \(\beta = 1\))?</p>""",
   r"""<p>No: we call <code>wald_hac(fit, R = diag(2), r = c(0, 1), h)</code>; <code>df = nrow(R)</code> = 2.</p>"""),
  (r"""<p>At \(h = 4\) the t-statistic of the mean error is −0.524. Compute the Wald statistic, the HAC standard error and the p-value.</p>""",
   r"""<p>\(W = 0.524^2 = 0.275\), \(\chi^2(1)\): p = 0.60. se = 0.128/0.524 = 0.244.</p>"""),
  ])

E("functions_evaluation.R", "dm_test()",
  "Consider the following homemade Diebold-Mariano test (R/functions_evaluation.R), used against each benchmark in 05.",
  "R/functions_evaluation.R", "dm_test <- function", "c(stat = stat, p = 2 * pnorm(-abs(stat)))", 1, [
  (r"""<p>Explain the objective of the function, the null hypothesis and the role of the loop over <code>k</code>.</p>""",
   r"""<p>Tests equal accuracy: \(d_t = L(e_{1t}) - L(e_{2t})\), H0: \(E(d_t) = 0\), \(DM = \bar d/\sqrt{lrv/n} \sim N(0,1)\). The loop adds the autocovariances of \(d\) up to lag \(h-1\) with Bartlett weights (long-run variance).</p>"""),
  (r"""<p>How many autocovariances are used for \(h = 1\) and \(h = 4\)?</p>""",
   r"""<p>0 and 3.</p>"""),
  (r"""<p>Our results against the AR(1):</p>""" +
   T(["h", "1", "2", "3", "4"], ["MSFE ratio", "0.76", "0.95", "0.94", "0.93"], ["DM p-value", "0.09", "0.64", "0.43", "0.44"]) +
   r"""<p>Interpret.</p>""",
   r"""<p>Our model has a lower MSFE at every horizon (24 % lower at \(h = 1\)). Significant only at \(h = 1\), at 10 %; at longer horizons we cannot reject equal accuracy.</p>"""),
  (r"""<p>Does the code need to be modified to compare absolute errors?</p>""",
   r"""<p>No: <code>loss = "absolute"</code> uses \(|e_1| - |e_2|\) (MAFE).</p>"""),
  (r"""<p>\(h = 2\), \(n = 50\), \(\bar d = -0.06\), \(\hat\gamma_0 = 0.20\), \(\hat\gamma_1 = 0.04\). Compute the long-run variance and DM, and conclude.</p>""",
   r"""<p>\(lrv = 0.20 + 2(1 - 1/2)(0.04) = 0.24\). \(DM = -0.06/\sqrt{0.24/50} = -0.87\), p = 0.39: not significant.</p>"""),
  ])
