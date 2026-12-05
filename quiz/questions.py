# Questions of the code quiz. One Q() per question:
#   Q(section, file, start, end, plus, title, question_html, answer_html)
# The code excerpt runs from the first line of `file` containing `start` to
# the first line from there containing `end`, plus `plus` lines (file = None:
# no excerpt). Formulas: \( ... \) inline, \[ ... \] on their own line.

QS = []


def Q(sec, file, start, end, plus, title, q, a):
    QS.append(dict(sec=sec, file=file, start=start, end=end, plus=plus, title=title, q=q, a=a))


# ---------------------------------------------------------------------------
S = "1. main.R and setup.R"

Q(S, "main.R", 'source(here::here("R", "setup.R"))', 'run_notebook("06', 0,
  "How main.R runs the project",
  r"""<p>What does <code>main.R</code> do, line by line? What does <code>run_notebook()</code> do with a <code>.qmd</code> file, and why is <code>run_cleaning</code> set to <code>FALSE</code>?</p>""",
  r"""<p>It loads <code>R/setup.R</code> (packages, functions, settings), then runs the notebooks 03 to 06 in order.</p>
<p><code>run_notebook()</code> uses <code>knitr::purl()</code> to extract the R code chunks of the Quarto notebook into a temporary <code>.R</code> file, and then <code>source()</code>s that file. So the notebooks are run as plain R code, without rendering HTML.</p>
<p><code>run_cleaning = FALSE</code>: the cleaned data in <code>data/processed/</code> are part of the project, so 03–06 can reproduce our results without downloading and cleaning again. With <code>TRUE</code>, 02 runs first, and 02 itself sources 01 (download and reading of the raw files).</p>
<p>The order matters only once: 06 reads <code>output/eval_absolute.csv</code>, written by 05 (variance of the out-of-sample errors used for the density forecast).</p>""")

Q(S, "R/setup.R", "packages <- c(", 'here::i_am("R/setup.R")', 0,
  "Packages and here::i_am()",
  r"""<p>Why do we check the packages with <code>requireNamespace()</code>? Why are only <code>here</code> and <code>ggplot2</code> loaded with <code>library()</code>? What does <code>here::i_am()</code> do?</p>""",
  r"""<p><code>requireNamespace(p, quietly = TRUE)</code> returns <code>TRUE/FALSE</code> without loading the package. The loop stops at the first missing one with a clear message ("Please install the package ..."), instead of failing in the middle of a script with a cryptic error.</p>
<p>The computations are in base R; packages are used only where our own code would be long (Excel files, downloads, X-13, unit-root critical values, report figures). <code>here()</code> and the <code>ggplot2</code> functions are used everywhere, so they are loaded. The others are used in a few places and called with <code>::</code> (e.g. <code>readxl::read_excel()</code>, <code>seasonal::seas()</code>, <code>urca::ur.df()</code>): the code shows which package a function comes from, and there are no name conflicts.</p>
<p><code>here::i_am("R/setup.R")</code> declares where this file sits in the project, so that <code>here()</code> always builds paths from the project root (the folder with <code>Forecasting.Rproj</code>), whatever the working directory is (e.g. when a notebook is rendered from <code>scripts/</code>).</p>""")

Q(S, "R/setup.R", "refresh_raw <- FALSE", "fcst_horizon", 0,
  "The main settings",
  r"""<p>Explain each setting. Why does estimation start in 2000? Why does the evaluation start in 2012Q4? Which quarters does the horizon of 12 cover?</p>""",
  r"""<ul>
<li><code>refresh_raw</code>: <code>FALSE</code> uses the raw files already in <code>data/raw/</code>; <code>TRUE</code> downloads the latest release of every series when 01 runs.</li>
<li><code>block_names</code>: the four blocks, always in this order (oil, rents, imported excl. oil, domestic excl. rents).</li>
<li><code>start_estimation = 2000Q1</code>: inflation in the early 1990s was four to five times higher in every block (03, section 2), the euro-area drivers only exist from about 2000, and sale prices (seasonal pattern of imported goods) are recorded by the BFS only since 2000.</li>
<li><code>first_origin = 2012Q4</code>: the first forecast origin of the recursive evaluation. It leaves about 12 years (51 quarters) for the first estimation and still gives 55 origins up to 2026Q2.</li>
<li><code>fcst_horizon = 12</code> quarters: from the last observation 2026Q3, the forecast covers 2026Q4 to 2029Q3, as required by the project.</li>
</ul>""")

Q(S, "R/setup.R", "arima_specs <- list(", "headline_ar1", 1,
  "Reading arima_specs",
  r"""<p>Read this list. For each of the three blocks, say which model is estimated, which dummies and which driver enter, and what <code>driver_lags</code>, <code>driver_sum</code> and <code>driver_path</code> mean. What are <code>headline</code> and <code>headline_ar1</code> used for?</p>""",
  r"""<ul>
<li><b>Rents</b>: ARIMA(3,1,0) with drift; impulse dummy 2000Q4; driver = mortgage rate, its changes lagged 1 and 2 quarters (<code>driver_lags = 2</code>, two coefficients); path "level" (held at its last value, 1.25 %).</li>
<li><b>Imported excl. oil</b>: ARIMA(2,1,0) with drift; period dummy 2009Q1–2016Q4 (strong franc) and impulse dummy 2011Q4; driver = euro-area goods prices in CHF, change lagged one quarter; path "mean".</li>
<li><b>Domestic excl. rents</b>: ARIMA(1,1,0) with drift; impulse dummy 2023Q1; driver = euro-area HICP with <code>driver_sum = 4</code>: one coefficient on the change of the HICP over the four previous quarters (last quarter's y-y euro-area inflation); path "mean".</li>
</ul>
<p><code>driver_path = "mean"</code>: in the forecast the driver grows at its average quarterly change since 2000. Used for price indices: holding their level constant would mean zero foreign inflation over three years.</p>
<p><code>headline</code> (ARIMA(0,1,1), lowest BIC on headline CPI) and <code>headline_ar1</code> (AR(1) on quarterly headline inflation) are the two model-based benchmarks of the evaluation in 05. Oil is not in this list: it is an ECM (<code>fit_ecm()</code>).</p>""")

Q(S, "R/setup.R", "rent      = list(order   = c(3, 1, 0)", 'driver  = "mortgage_rate", driver_lags = 2)', 0,
  "Write the rent equation",
  r"""<p>Write down the full equation that is estimated for rents, with every term. \(y_t\) = 100 × log of the seasonally adjusted rent index, \(m_t\) = mortgage rate.</p>""",
  r"""<p>With \(\Delta y_t = y_t - y_{t-1}\) (quarterly rent inflation in %):</p>
\[\Delta y_t = \mu + \delta\, D_t^{2000Q4} + b_1 \Delta m_{t-1} + b_2 \Delta m_{t-2} + x_t\]
\[x_t = a_1 x_{t-1} + a_2 x_{t-2} + a_3 x_{t-3} + \varepsilon_t\]
<p>\(\mu\) = drift (mean growth at a constant mortgage rate, 0.39 % per quarter), \(D_t\) = 1 in 2000Q4 only, \(b_1, b_2\) = effect of the mortgage rate (0.97 and 0.72), \(a_1..a_3\) = AR(3) coefficients (0.84, −0.67, 0.50), \(\varepsilon_t\) white noise. In the forecast \(D = 0\) and \(\Delta m = 0\) once the observed lags run out (rate held at 1.25 %).</p>""")

Q(S, "R/setup.R", "dom_xrent = list(order   = c(1, 1, 0)", 'driver_sum = 4, driver_path = "mean")', 0,
  "Write the domestic-goods equation",
  r"""<p>Write the equation for domestic goods excl. rents. What does <code>driver_sum = 4</code> mean in terms of the euro-area HICP \(h_t\)? Why use one coefficient on a 4-quarter change rather than 4 lags?</p>""",
  r"""\[\Delta y_t = \mu + \delta D_t^{2023Q1} + b\,(h_{t-1} - h_{t-5}) + x_t, \qquad x_t = a_1 x_{t-1} + \varepsilon_t\]
<p>\(h_{t-1} - h_{t-5}\) is the year-on-year euro-area inflation of the previous quarter (in %, since \(h = 100\log\)). In the code the regressor is the sum of the lagged levels \(h_{t-1}+\dots+h_{t-4}\); after differencing by <code>arima()</code> it becomes exactly \(h_{t-1}-h_{t-5}\).</p>
<p>Why: one parameter instead of four (BIC prefers it), and the y-y change has no seasonality, so the HICP can be used without seasonal adjustment. Estimate: \(b = 0.055\) per quarter, about 0.2 pp per year for 1 pp of euro-area inflation.</p>""")

Q(S, "R/setup.R", "# Oil scenario", "oil_shock_size", 0,
  "Oil scenario settings",
  r"""<p>Where are these two settings used, and what would you change to simulate a 30 % fall of Brent from 2028Q1?</p>""",
  r"""<p>They are used in 06, section 3: the Brent path is the random walk (last value held) plus a permanent jump of <code>log100(1 + oil_shock_size/100)</code> from <code>oil_shock_date</code>. The ECM is re-run with this path, and the headline aggregation is redone with the other blocks unchanged.</p>
<p>For −30 % from 2028Q1: <code>oil_shock_date &lt;- as.Date("2028-01-01")</code> and <code>oil_shock_size &lt;- -30</code>. Only <code>R/setup.R</code> changes; the fan chart subtitle is built from these two values.</p>""")

Q(S, None, "", "", 0,
  "Running scripts on their own",
  r"""<p>A teammate opens <code>06_forecasting.qmd</code> in a fresh R session and runs it alone. Does it work? What does it need from the other scripts?</p>""",
  r"""<p>Yes: every script starts with <code>source(here::here("R", "setup.R"))</code>, which loads the packages, functions and settings, and reads its data from files (<code>data/processed/</code>). 06 also reads <code>output/eval_absolute.csv</code>, written by 05, for the variances of the forecast errors. As this file is in the project, 06 runs alone; but if the models change, 05 must be re-run before 06, otherwise the density uses old errors.</p>""")


# ---------------------------------------------------------------------------
S = "2. Raw data (01_load_data.R)"

Q(S, "R/functions_data.R", "raw <- function(file)", "needs_download <-", 0,
  "When is a file downloaded?",
  r"""<p>What do <code>raw()</code> and <code>needs_download()</code> return? Why do we not download every file on every run?</p>""",
  r"""<p><code>raw(file)</code> returns the path <code>data/raw/file</code>. <code>needs_download(file)</code> is <code>TRUE</code> if the file is not there yet, or if <code>refresh_raw = TRUE</code>.</p>
<p>Reproducibility: a normal run uses the snapshots in <code>data/raw/</code>, so everyone gets exactly our results even after the BFS or SECO publish revised data. Updating is a deliberate choice (<code>refresh_raw = TRUE</code>), and <code>download_log.csv</code> records the date of each file.</p>""")

Q(S, "R/functions_data.R", "download_raw <- function", "write.csv(entry[order(entry$file), ], log_file", 1,
  "download_raw()",
  r"""<p>Walk through <code>download_raw()</code>. Why the browser user agent and HTTP/1.1? What happens if a download fails?</p>""",
  r"""<p>It creates a curl handle and downloads <code>url</code> to <code>dest</code> exactly as the source serves it (raw files are never edited). Some servers (SECO) refuse requests that do not look like a browser, and some break over HTTP/2, so we send <code>useragent = "Mozilla/5.0"</code> and force HTTP/1.1 (<code>http_version = 2</code> is curl's code for 1.1). <code>failonerror = TRUE</code> turns HTTP errors (404, 403) into R errors.</p>
<p>The download is wrapped in <code>try(..., silent = TRUE)</code>: on error it returns an object of class <code>"try-error"</code> instead of stopping. We then delete the partial file with <code>unlink()</code> (never keep a broken file) and stop with the file name and URL. On success the last lines write file, source, URL and date into <code>download_log.csv</code>: the old line of this file is replaced (<code>log$file != basename(dest)</code>) and the table is sorted by file name.</p>""")

Q(S, "R/functions_data.R", "bfs_latest <- function", 'rel == "master"', 1,
  "Latest BFS release",
  r"""<p>Why can we not hard-code the download link of the BFS CPI file? How does <code>bfs_latest()</code> find the newest release?</p>""",
  r"""<p>Each BFS release gets a new asset id, so the download link changes every month; only the BFS number (e.g. <code>su-d-05.02.66</code>) stays the same. <code>bfs_latest()</code> asks the BFS DAM API for all assets with this number, takes the one with the largest <code>damId</code> (the newest release) and returns its "master" link, i.e. the file itself.</p>""")

Q(S, "scripts/01_load_data.R", "x <- as.data.frame(readxl::read_excel(raw(f_cpi)", "cpi_index <- do.call(rbind, pieces)", 1,
  "Reading the CPI file",
  r"""<p>Explain each step. What are the columns matching <code>^[0-9]{5}$</code>, why <code>!duplicated(x$Code)</code>, and what does <code>do.call(rbind, pieces)</code> do?</p>""",
  r"""<ul>
<li><code>skip = 3</code>: the header is in row 4; <code>"..."</code> (not yet available) is read as <code>NA</code>.</li>
<li><code>x[!is.na(x$PosNo), ]</code> drops the footnotes under the table.</li>
<li><code>!duplicated(x$Code)</code>: the total and the main groups appear twice (again above the special aggregates); we keep the first row of each code.</li>
<li>The monthly columns have Excel date numbers with five digits as headers (e.g. 30286 = 1982-12-01), hence the regex in <code>grep(..., value = TRUE)</code>.</li>
<li>The loop builds one data frame per month: code, position, level, COICOP (leading apostrophe removed with <code>sub()</code>), item name, the date (<code>excel_date()</code>) and the index (<code>as.numeric</code>, because footnote text made some columns character).</li>
<li><code>do.call(rbind, pieces)</code> stacks the list of data frames into one: one row per item and month (long format).</li>
</ul>""")

Q(S, "R/functions_data.R", "excel_date <- function", "excel_date <- function", 0,
  "excel_date()",
  r"""<p>Why the origin 1899-12-30?</p>""",
  r"""<p>Excel stores a date as the number of days since 1899-12-30 (Excel's day 1 is 1900-01-01, and Excel wrongly counts 29 Feb 1900, which is why the origin is the 30th and not the 31st). <code>as.Date(30286, origin = "1899-12-30")</code> gives 1982-12-01.</p>""")

Q(S, "scripts/01_load_data.R", "f_brent <- ", "brent_usd = x[, 2])", 0,
  "Brent from the EIA",
  r"""<p>Where does the Brent price come from, and why is the date changed with <code>format(..., "%Y-%m-01")</code>?</p>""",
  r"""<p>From the U.S. Energy Information Administration (series RBRTE, Europe Brent spot price FOB, USD per barrel, monthly average), the original source of FRED's series MCOILBRENTEU, with the same values. The Excel sheet "Data 1" has two title rows (<code>skip = 2</code>).</p>
<p>The EIA dates each month on the 15th; all our other monthly series are dated on the 1st. <code>format(date, "%Y-%m-01")</code> writes the year and month with day 01, and <code>as.Date()</code> turns it back into a date, so the merges by date with the exchange rate and the CPI work.</p>""")

Q(S, "R/functions_data.R", "eurostat_url <- function", "compressed=false", 1,
  "Eurostat API key",
  r"""<p>Decode the key <code>"M.I25.TOTAL+TOT_X_NRG.EA"</code> used for <code>prc_hicp_minr</code>.</p>""",
  r"""<p>One value per dimension, separated by dots: <code>M</code> = monthly, <code>I25</code> = index 2025 = 100, <code>TOTAL+TOT_X_NRG</code> = two series (all items, and all items excluding energy; "+" means "or"), <code>EA</code> = euro area (changing composition). The API returns an SDMX-CSV file with one row per month and series (<code>TIME_PERIOD</code>, <code>OBS_VALUE</code>), turned into dates with <code>month_date()</code> ("2026-11" → 2026-11-01). The goods index uses <code>M.I25.GD.EA</code> (GD = all goods).</p>""")

Q(S, "scripts/01_load_data.R", "f_bwo <- ", "reference_rate[order(reference_rate$valid_from), ]", 0,
  "The hand-copied BWO file",
  r"""<p>Why does the script stop if the BWO file is missing instead of downloading it? What does <code>percent()</code> fix?</p>""",
  r"""<p>The Federal Office for Housing publishes the mortgage reference rate only as a table on its web page, with no API or file. We copied it by hand into <code>bwo_reference_rate.xlsx</code>; it is the only raw file not downloaded by the script, so if it is missing the script cannot recreate it and stops with a clear message (see README).</p>
<p><code>percent()</code>: the rates are text like "1,25 %", but when the table was pasted Excel turned whole numbers like "2 %" into the number 0.02. <code>percent()</code> parses the text with a decimal comma, and multiplies the plain numbers by 100, so both become 1.25, 2, ...</p>""")

Q(S, "scripts/01_load_data.R", "# 10. Variable mortgage rate", "variable_mortgage_rate = x$Value)", 0,
  "Why a second mortgage rate?",
  r"""<p>Why do we load the SNB variable mortgage rate in addition to the BWO reference rate?</p>""",
  r"""<p>The federal reference rate exists only since September 2008. Before, rent adjustments were legally tied to the variable mortgage rate of the leading local bank. Our sample starts in 2000, so we need a rate for 2000–2008: we use the SNB average variable mortgage rate up to 2008Q3 and the reference rate from 2008Q4 (spliced in 02).</p>""")


# ---------------------------------------------------------------------------
S = "3. Cleaning (02_dta_cleaning.qmd)"

Q(S, "scripts/02_dta_cleaning.qmd", "series_codes <- c(\"100_100\"", "cpi_index_clean <- to_wide(", 0,
  "The five CPI series",
  r"""<p>Which five series do we keep and why? Which two blocks are not published by the BFS?</p>""",
  r"""<p>Headline (100_100), petroleum products (112_101), housing rental (113_101), domestic products (1819_118) and imported products (1819_119), one column each: <code>series_codes</code> maps each BFS code to a column name, and <code>to_wide()</code> turns the long table (one row per code and month) into one column per series.</p>
<p>Our blocks are oil products, rents, imported excl. oil and domestic excl. rents. The BFS does not publish the last two, so we build them: imported minus oil, domestic minus rents, assuming all oil products are imported and all rents domestic.</p>""")

Q(S, "R/functions_data.R", "check_series <- function", "missing    = length(seq", 1,
  "The completeness check",
  r"""<p>How does <code>check_series()</code> find missing months? What must the result be?</p>""",
  r"""<p><code>seq(min(date), max(date), by = "month")</code> lists every month between the first and the last date; its length minus the number of rows is the number of missing months. <code>sum(duplicated(date))</code> counts repeated months and <code>sum(is.na(...))</code> the missing values in all other columns. All three must be 0. 02 calls it for every cleaned series (<code>by = "quarter"</code> for quarterly data).</p>""")

Q(S, "scripts/02_dta_cleaning.qmd", "x <- policy_rates[policy_rates$series %in%", "source      = ifelse(is.na(x$LZ)", 0,
  "Policy rate, GDP, unemployment",
  r"""<p>What does <code>ifelse(is.na(x$LZ), (x$UG0 + x$OG0) / 2, x$LZ)</code> do? Do our final models use the policy rate, GDP or unemployment?</p>""",
  r"""<p>Until May 2019 the SNB set a target range for the 3-month Libor (UG0, OG0), since June 2019 the SNB policy rate (LZ). <code>ifelse()</code> takes LZ where it exists, otherwise the midpoint of the range; the two do not overlap and there is no jump at the switch (−0.75 % in May and June 2019).</p>
<p>No: the policy rate, GDP and unemployment are cleaned as candidate drivers but not used in the final models. Each block got the driver with the clearest economic link (mortgage rate for rents, euro-area prices for goods), and these were selected by BIC. Be ready to say this openly.</p>""")

Q(S, "scripts/02_dta_cleaning.qmd", "brent_chf <- merge(brent_clean", "brent_chf$brent_chf <-", 0,
  "Brent in CHF",
  r"""<p>Which months does <code>merge()</code> keep here? Is Brent in CHF used in the oil model?</p>""",
  r"""<p><code>merge()</code> without <code>all = TRUE</code> keeps only months that exist in both series (an inner join): CHF/USD starts in August 1987, so the first Brent months (May–July 1987) are dropped. Brent in CHF = USD per barrel × CHF per USD.</p>
<p>It is not used in the ECM: in 03 we test whether Brent and the USD rate have the same long-run effect (then only Brent in CHF would matter). Equal elasticities are rejected (t = 3.88), so the ECM uses Brent in USD and CHF/USD separately. Brent in CHF only appears in the unit-root table.</p>""")

Q(S, "scripts/02_dta_cleaning.qmd", "block_items <- data.frame(", "cpi_weights_clean[[b]][i] <- cpi_weights_clean[[b]][i - 1]", 2,
  "Block weights by year",
  r"""<p>Why two <code>merge()</code>, one with <code>block_items</code> and one with <code>block_codes</code>? What do <code>tapply()</code> and the last loop do?</p>""",
  r"""<p>Baskets before 2015 have no codes, only position numbers that differ by basket, so they are matched on (basket, pos_no); from 2015 on (basket, code). Rent = housing rental, oil = heating oil + fuel. <code>tapply(weight, year, sum)</code> sums the weights of the items of a block by year, and the result is placed in a table with one row per year 1982–2026 (years without a basket get <code>NA</code>).</p>
<p>The last loop fills the rent and oil weights forward (an <code>NA</code> takes the value of the year before), because before 2000 a basket weight stays valid until the next basket. Domestic and imported weights are only in this file from 2016 (recovered below for earlier years).</p>""")

Q(S, "scripts/02_dta_cleaning.qmd", "december <- cpi_index_clean[month_of", "w_recovered$w_imported_rec[i] <- 100 * sum(x * y) / sum(x^2)", 1,
  "Recovering the imported weight",
  r"""<p>Derive the regression used to recover the imported weight before 2016. Why no constant? How do we know it works?</p>""",
  r"""<p>With each index divided by its value in the previous December (ratio \(r\)), the CPI is \(r_{tot} = w\, r_{imp} + (1-w)\, r_{dom}\) with \(w\) = imported share. Subtract \(r_{dom}\):</p>
\[r_{tot} - r_{dom} = w\,(r_{imp} - r_{dom}) \quad\Longrightarrow\quad y = w\,x\]
<p>One unknown \(w\) per year, estimated by least squares on the 12 months without constant (the true relation has none): \(\hat w = \sum xy / \sum x^2\), times 100 for %. Check: for 2016+ where the BFS publishes the weights, the recovered ones differ by less than 0.04 pp (rounding of the published indices), so the method is exact.</p>""")

Q(S, "scripts/02_dta_cleaning.qmd", "m    <- cpi_index_clean[year_of(cpi_index_clean$date) >= 1983", "r_dom_xrent <- (w$w_domestic", 0,
  "Building imported excl. oil",
  r"""<p>Derive the formula of <code>r_imp_xoil</code>. Why must we work with ratios to the previous December rather than with the index levels?</p>""",
  r"""<p>The CPI is a chain index: the BFS re-weights every December, and within a year the aggregate ratio is the weighted mean of the component ratios. Imported = oil + imported excl. oil:</p>
\[w_{imp}\, r_{imp} = w_{oil}\, r_{oil} + (w_{imp} - w_{oil})\, r_{imp\_xoil} \;\Rightarrow\; r_{imp\_xoil} = \frac{w_{imp} r_{imp} - w_{oil} r_{oil}}{w_{imp} - w_{oil}}\]
<p>Same for domestic minus rents. This holds for ratios within a year with that year's weights, not for index levels across years, because the weights change each December. The years are then chained back together.</p>""")

Q(S, "scripts/02_dta_cleaning.qmd", "# 3. Chain the years", "cpi_dom_xrent = 100 * cpi_dom_xrent / cpi_dom_xrent[dec_2025])", 0,
  "Chaining the years",
  r"""<p>Explain the loop that builds <code>link_imp</code>, and the rebasing step.</p>""",
  r"""<p>The ratio of a December is December over the previous December. The level of the index in year \(Y\) is the product of all previous December ratios times the ratio within year \(Y\). The link of the first year is 1; the loop sets the link of year \(Y\) = link of year \(Y-1\) × the December ratio of year \(Y-1\) (<code>dec</code> finds that December), so it is the product of the previous years only. Then index = 100 × link × ratio (<code>match(year, years)</code> gives each month the link of its year).</p>
<p>Rebasing: we divide by the value of December 2025 and multiply by 100, so the two built blocks have the same base as the published BFS indices (Dec 2025 = 100).</p>""")

Q(S, "scripts/02_dta_cleaning.qmd", "quarter  <- quarter_start(monthly$date)", "quarterly_data <- quarterly_data[!is.na(quarterly_data$cpi_total), ]", 0,
  "Monthly to quarterly",
  r"""<p>How is a quarterly value computed, and why the condition <code>sum(in_quarter) == 3</code>?</p>""",
  r"""<p>Quarterly value = average of the three months (standard for price indices; <code>quarter_start()</code> dates the quarter by its first month, e.g. 2026-08-01 → 2026-07-01). A quarter is kept only if all three months exist, so the last, incomplete quarter is not averaged over one or two months (which would bias it, e.g. with the seasonal pattern).</p>""")

Q(S, "scripts/02_dta_cleaning.qmd", "months <- seq(as.Date(\"2008-10-01\")", "mortgage_rate$variable_rate, mortgage_rate$reference_rate)", 0,
  "Splicing the mortgage rate",
  r"""<p>How is the monthly reference rate built from the announcements? Why is the splice at 2008Q4 not a problem for the model?</p>""",
  r"""<p>For each month from October 2008, <code>valid</code> holds the rates announced on or before the first day of that month, and <code>valid[length(valid)]</code> takes the last one (a step series). Both series are averaged by quarter (<code>to_quarterly()</code>), then the variable rate is used up to 2008Q3 and the reference rate from 2008Q4.</p>
<p>At the splice the two are close (about 3.3–3.5 %), and the model uses the quarterly change of the rate, so a small level difference does not matter. Both rates play the same legal role for rents (Art. 13 VMWG: +0.25 pp allows up to +3 % rent).</p>""")

Q(S, "scripts/02_dta_cleaning.qmd", "goods_q   <- to_quarterly(hicp_ea_goods", "ea_goods_chf = ea_goods_chf$goods_sa + log100", 0,
  "Euro-area goods prices in CHF",
  r"""<p>Explain the three steps: X-13, the backcast of 1999Q4, and <code>goods_sa + log100(value)</code>.</p>""",
  r"""<ul>
<li>The goods HICP is seasonal (sales), and it enters the model as a one-quarter change, so we adjust it with X-13 (log transformation, <code>final()</code> = adjusted series).</li>
<li>It starts in 2000Q1, but the model uses the lagged level, so 2000Q1 needs a value for 1999Q4. We backcast that single quarter with the change of the all-items HICP between 1999Q4 and 2000Q1.</li>
<li>Price in CHF = price in EUR × CHF per EUR. In logs a product is a sum: \(100\log(P\cdot S) = 100\log P + 100\log S\).</li>
</ul>""")

Q(S, "scripts/02_dta_cleaning.qmd", "x <- hicp_ea[hicp_ea$coicop18 == \"TOTAL\", ]", "hicp_ea_q <- data.frame(date = hicp_ea_q$date", 0,
  "Euro-area HICP not adjusted",
  r"""<p>The euro-area HICP is strongly seasonal. Why do we not seasonally adjust it, while we do adjust the goods HICP?</p>""",
  r"""<p>For domestic goods the HICP enters as its change over four quarters (<code>driver_sum = 4</code>), i.e. a year-on-year change, in which the seasonal pattern cancels (same quarter compared with the same quarter). The goods HICP enters as a one-quarter change (<code>lag1</code>), where seasonality would remain, so it must be adjusted.</p>""")

Q(S, "scripts/02_dta_cleaning.qmd", "drivers <- merge(mortgage_rate[", "write_data(drivers", 0,
  "Saving the drivers",
  r"""<p>Why <code>merge(..., all = TRUE)</code> here, and not the default?</p>""",
  r"""<p>The three drivers start at different dates (the mortgage rate in 1980, the HICP in 1996, goods prices in 1999Q4). <code>all = TRUE</code> (a full join) keeps every quarter of every series, with <code>NA</code> where a series has no value, so no driver loses its early observations, which are needed to compute the lags at the start of the estimation sample. Missing values only appear before 2000, outside the estimation sample.</p>""")


# ---------------------------------------------------------------------------
S = "4. Data for the models (functions_data.R)"

Q(S, "R/functions_data.R", "Notation: y = 100 * log(index)", "(log approximation)", 0,
  "Why 100 × log?",
  r"""<p>Why do we model \(y = 100\log(\text{index})\)? What is \(y_t - y_{t-4}\)?</p>""",
  r"""<p>\(\Delta y_t = 100(\log P_t - \log P_{t-1}) \approx\) quarterly inflation in %, and \(y_t - y_{t-4} \approx\) year-on-year inflation in % (our target). Logs also turn the multiplicative growth of prices into additive changes, make the variance more stable over time, and let ARIMA(p,1,q) on \(y\) be an ARMA model of inflation. The approximation error is small for usual inflation rates (exact: \(e^{x/100}-1\)).</p>""")

Q(S, "R/functions_data.R", "load_quarterly <- function(start)", 'for (k in 1:4) drivers[[paste0(v, "_l", k)]]', 1,
  "Lags before cutting the sample",
  r"""<p>Why are the lagged levels <code>x_l1</code> ... <code>x_l4</code> of the drivers computed before the sample is cut to <code>start</code>?</p>""",
  r"""<p>The first quarter of the sample (2000Q1) needs \(x_{1999Q4}, x_{1999Q3}, \dots\) as regressors. If we cut first and lagged afterwards, these lags would be <code>NA</code> and we would lose the first quarters of the estimation sample. Computed on the full series, they are filled from the data before 2000. (This is also why the goods index needs its backcast 1999Q4 value.)</p>""")

Q(S, "R/functions_data.R", "# Weights by year, drivers by date", "# headline y-y inflation", 0,
  "Block weights and log variables",
  r"""<p>How are the weights of the two built blocks obtained? What is <code>pi_cpi</code>?</p>""",
  r"""<p>Weights are merged by year (<code>merge(..., by = "year")</code>), drivers by date; then the sample is cut at <code>start</code>. Imported excl. oil = imported − oil, domestic excl. rents = domestic − rents (all oil imported, all rents domestic). The four block weights add up to 100.</p>
<p><code>pi_cpi = y_cpi - lag_k(y_cpi, 4)</code> is observed headline year-on-year inflation in %, our target variable. The <code>y_...</code> columns are 100 × log of each index, Brent and CHF/USD.</p>""")

Q(S, "R/functions_data.R", "latest_weights <- function", "w_dom_xrent)", 1,
  "Weights over the horizon",
  r"""<p>Which weights are used for the forecast, and what assumption does this make?</p>""",
  r"""<p>The weights of the last observed year (2026): domestic excl. rents 59 %, imported excl. oil 20 %, rents 19 %, oil 2 %. They are held fixed over the whole horizon (a random walk on the weights, doc eq. 25): the best guess for next year's basket is this year's basket. In reality the BFS re-weights every December, but the weights change slowly.</p>""")


# ---------------------------------------------------------------------------
S = "5. Descriptive analysis and seasonality (03)"

Q(S, "scripts/03_descriptive_analysis.qmd", "inflation <- NULL", "yoy       = y - lag_k(y, 4)))", 1,
  "q-o-q and y-o-y in long format",
  r"""<p>What does this loop produce, and why are the lags computed inside the loop, on each series separately?</p>""",
  r"""<p>One row per quarter and series (headline and four blocks), with the log level, the quarterly change <code>qoq</code> and the change over four quarters <code>yoy</code>, both in %. <code>lag_k()</code> is applied to the vector of one series before it is stacked with <code>rbind()</code>. Lagging the stacked table instead would give the first rows of one series the last values of the previous series.</p>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "# Quarterly inflation (q-o-q, in %), whole sample from 2000", "round(tapply(d$yoy, list(d$period, d$series), mean), 2)", 0,
  "What the statistics told us",
  r"""<p>Which modelling decisions come from these two tables?</p>""",
  r"""<ul>
<li>The blocks behave very differently (oil's sd is 23 times that of rents): this supports modelling them separately (bottom-up).</li>
<li>Imported excl. oil has a negative mean (−0.12 % per quarter), coming from the strong-franc years 2009–2016 (−1.8 % y/y). A drift estimated from 2000 would extrapolate this deflation, so we add a strong-franc dummy and the drift measures growth outside that period.</li>
<li>Its q-o-q sd (1.89) is large while its y/y inflation is smooth: the volatility is seasonal (sales), which we test next.</li>
<li>Inflation in 1988–1993 was four to five times higher: the estimation sample starts in 2000.</li>
</ul>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "# Correlation of the quarterly changes, from 2000", "round(cor(qoq), 2)", 0,
  "Oil and its drivers",
  r"""<p>What are the correlations, and why do we still keep the exchange rate in the oil model although its correlation with oil products is only 0.09?</p>""",
  r"""<p>Oil products vs Brent 0.78, vs CHF/USD 0.09, Brent vs CHF/USD −0.22 (when the dollar weakens, oil priced in dollars tends to rise). Quarterly changes of the exchange rate are small compared with Brent, so they hardly show in the correlation of changes. But for the level, a weaker franc raises the CHF price of oil: in the long-run relation the USD coefficient is 0.60 and significant, and the cointegration test needs both variables.</p>""")

Q(S, "R/functions_seasonal.R", "seasonal_test <- function", "data.frame(f_stat = round", 0,
  "The seasonality F-test",
  r"""<p>What regression is estimated, what is H0, and what are the degrees of freedom of the F statistic?</p>""",
  r"""<p>\(\pi^{qoq}_t = c + \gamma_2 Q2_t + \gamma_3 Q3_t + \gamma_4 Q4_t + u_t\): the three dummies are built by hand from <code>quarter_of(date)</code>, Q1 is the reference. H0: \(\gamma_2=\gamma_3=\gamma_4=0\), all quarters have the same mean inflation.</p>
\[F = \frac{R^2/3}{(1-R^2)/(n-4)} \sim F(3,\, n-4)\]
<p>3 restrictions, \(n-4\) residual degrees of freedom (4 coefficients). Under H0 the restricted model is a constant only, so the F-test of all slopes can be written with \(R^2\). p-value: <code>pf(f_stat, 3, n - 4, lower.tail = FALSE)</code>. \(R^2\) = share of q-o-q inflation explained by the quarter.</p>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "tests <- NULL", "tests <- rbind(tests", 3,
  "Why test on two halves?",
  r"""<p>Why do we run the test on 2000–2012 and 2013–2026 separately, and what did we conclude for the choice of the adjustment method?</p>""",
  r"""<p>To see whether the seasonal pattern is stable. For imported goods it weakens strongly (Q3 from −2.64 to −1.13, Q4 from +1.84 to +0.23), as sales lose importance. Fixed quarter dummies would assume a constant pattern, so we use X-13ARIMA-SEATS, which lets the seasonal component evolve over time. Results: imported (R² 0.67) and domestic (0.44) seasonal; rents never (p = 0.59); oil only weakly on the full sample (p = 0.01).</p>""")

Q(S, "R/functions_seasonal.R", "x13_adjust <- function", "list(model = m", 3,
  "x13_adjust()",
  r"""<p>Explain the options of <code>seas()</code>, what <code>s10</code> is, and how <code>sa</code> and <code>sf_fc</code> are computed. What happens for rents?</p>""",
  r"""<ul>
<li><code>transform.function = "log"</code>: multiplicative decomposition, consistent with modelling logs. Other defaults kept: automatic ARIMA, automatic outlier detection, SEATS.</li>
<li><code>seats.appendfcst = "yes"</code> and <code>forecast.maxlead = h</code>: X-13 also forecasts the seasonal factors \(h\) quarters ahead; <code>seats.save = "s10"</code> returns them (factors around 1, e.g. 1.01).</li>
<li>\(sf = 100\log(s10)\) puts the factors on our scale; \(sa = 100\log(\text{index}) - sf\) for the sample, \(sf\_fc\) = the next \(h\) values.</li>
<li>Rents: X-13 finds no seasonality, <code>s10</code> is <code>NULL</code>, so \(sf = 0\) and \(sa = y\).</li>
</ul>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "x13_summary <- NULL", "qs_p_adjusted = round", 2,
  "QS test and X-13 outliers",
  r"""<p>What is the QS test and what should we see before and after adjustment? Which outliers does X-13 find, and what do we do with them?</p>""",
  r"""<p>QS: H0 = no seasonality (based on autocorrelations at seasonal lags). Before adjustment it should reject for seasonal series (imported and domestic p = 0.000), after adjustment it should not (p = 0.063 and 0.936).</p>
<p>X-13 finds three level shifts (LS): 2000Q4 rents, 2011Q4 imported goods (franc peak), 2023Q1 domestic goods (electricity tariffs). A level shift is part of the trend, so it stays in the adjusted series; we model it with an impulse dummy in growth in each ARIMA (section 5).</p>""")


# ---------------------------------------------------------------------------
S = "6. Stationarity and cointegration (03)"

Q(S, "scripts/03_descriptive_analysis.qmd", "unit_roots <- NULL", "kpss_diff  = kpss_d@teststat", 1,
  "ADF and KPSS",
  r"""<p>Why <code>type = "trend"</code> in levels and <code>"drift"</code> in differences? What are the null hypotheses of ADF and KPSS, and how are lags chosen?</p>""",
  r"""<p>Price levels trend upwards, so the test in levels must allow a constant and a trend (otherwise a trend-stationary series looks like a unit root). In differences (inflation) there is no trend but a non-zero mean, so a constant only. KPSS: <code>"tau"</code> = trend, <code>"mu"</code> = constant, same logic.</p>
<p>ADF: H0 = unit root, reject if the statistic is below the 5 % critical value (more negative). KPSS: H0 = stationary, reject if above. ADF lags: up to 4 (one year), chosen by BIC (<code>selectlags = "BIC"</code>). <code>teststat[1]</code> is the \(\tau\) statistic on the lagged level.</p>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "unit_roots$level_stationary <-", "unit_roots[, 2:9] <- round", 1,
  "Conclusion: I(1)",
  r"""<p>What does <code>level_stationary</code> require, and what is the conclusion for \(d\)?</p>""",
  r"""<p>Stationary = ADF rejects the unit root AND KPSS does not reject stationarity; using both tests makes the conclusion robust (each has low power in one direction). All series are I(1): unit root in levels (ADF does not reject, KPSS rejects), stationary in first differences (ADF between −3.56 and −7.76 vs −2.88). So \(d = 1\) in the ARIMA models: we model inflation, not the price level. Since oil, Brent and USD are all I(1), we can test for cointegration.</p>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "lr_const <- lm(", "summary(lr_trend)$coefficients", 0,
  "Long-run oil relation",
  r"""<p>Why does the long-run relation include a trend? Why is the Brent elasticity below 1? Can we use the t-statistics of this regression?</p>""",
  r"""<p>With a constant only, the USD coefficient has the wrong sign (−0.09) and there is no cointegration. With a trend: Brent 0.42, USD 0.60, trend 0.41 % per quarter (about 1.6 % per year). The trend captures per-litre taxes (mineral oil tax, CO2 levy since 2008) and distribution margins that rise independently of crude prices. These fixed components are also why a 1 % rise in crude raises the retail price by less than 1 %.</p>
<p>The t-statistics are not valid (regressors are I(1), residuals autocorrelated): the coefficients are super-consistent under cointegration, but inference must use the Engle-Granger test, not these t's.</p>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "# Is the long-run residual (the gap) stationary?", "eg$cointegrated <- eg$eg_stat < eg$cv_5pct", 0,
  "Engle-Granger test",
  r"""<p>Why <code>type = "none"</code>? Why are the critical values −3.74 / −4.10 and not the usual ADF ones? What is the result?</p>""",
  r"""<p>The residuals of an OLS regression with a constant have mean zero by construction, so the ADF regression needs no constant. OLS chooses the coefficients that minimise the residual variance, so the residuals look more stationary than a true series would: the usual ADF critical values would reject too often. We use MacKinnon (2010) values for 3 variables at 5 %: −3.74 with constant, −4.10 with constant and trend.</p>
<p>Result: with a constant only −3.18 (no rejection, no cointegration); with a trend −5.87 < −4.10: oil products, Brent and USD are cointegrated, so an ECM is appropriate.</p>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "d_oil   <- diff(oil$oil)", "granger_test(d_usd,   d_oil, 4)", 0,
  "Granger test for exogeneity",
  r"""<p>What does <code>granger_test(d_brent, d_oil, 4)</code> test, how is the statistic computed, and why do we need it?</p>""",
  r"""<p>It compares a regression of \(\Delta brent_t\) on a constant and its own 4 lags (restricted) with one that adds 4 lags of \(\Delta oil_t\) (unrestricted). H0: past Swiss oil product inflation does not help predict Brent. <code>granger_test()</code> (<code>R/functions_evaluation.R</code>) builds the lag matrices in a loop and computes \(F = \frac{(RSS_r - RSS_u)/L}{RSS_u/(n - 2L - 1)} \sim F(L, n-2L-1)\). The single-equation ECM treats Brent and USD as given (exogenous); if Swiss prices fed back into them, we would need a system (VECM). Results: p = 0.33 (Brent) and 0.26 (USD), no feedback. Economically obvious: Switzerland is too small to move the world oil price.</p>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "# If b_brent = b_usd, only Brent in CHF matters", "summary(lm(oil ~ I(brent + usd)", 0,
  "Testing equal elasticities",
  r"""<p>Show why the coefficient on <code>usd</code> in this regression equals \(b_{usd} - b_{brent}\).</p>""",
  r"""\[b_{brent}\, brent + b_{usd}\, usd = b_{brent}\,(brent + usd) + (b_{usd} - b_{brent})\, usd\]
<p>So with regressors \((brent+usd)\) and \(usd\), the coefficient on \(usd\) is the difference, and its t-test tests H0: equal elasticities. If equal, only \(brent + usd\) = log Brent in CHF would matter. Result: difference 0.18, t = 3.88, rejected: we keep the two variables separate. <code>I()</code> makes R compute the sum instead of reading <code>+</code> as "add a regressor".</p>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "ecm_sample <- ecm_data[6:nrow", "lb_p    = ljung_box", 2,
  "Number of lags in the ECM",
  r"""<p>Why rows 6 to n? What did BIC choose and what else do we check?</p>""",
  r"""<p>Differencing loses one quarter and 4 lags lose four more, so the model with 4 lags starts at row 6. All models (0 to 4 lags) are estimated on the same sample, otherwise their BIC would not be comparable (different \(n\)). BIC selects 1 lag (514 vs 523 with none); residuals show no autocorrelation (Ljung-Box p = 0.36), and \(\alpha\) is negative and significant for every lag length.</p>""")


# ---------------------------------------------------------------------------
S = "7. ARIMA model selection (03)"

Q(S, "R/functions_models.R", "arima_drift <- function", "xreg = cbind(drift = 1:length(y), X))", 1,
  "Drift as a regressor",
  r"""<p>Why is the drift entered as <code>xreg = 1, 2, ..., n</code> instead of using <code>include.mean</code>?</p>""",
  r"""<p>With \(d = 1\), <code>arima()</code> ignores <code>include.mean</code>: the model for \(\Delta y\) would have mean zero. <code>arima()</code> differences the regressors together with \(y\), so a linear trend \(t\) in levels becomes \(\Delta t = 1\) after differencing, i.e. a constant \(\mu\) in the inflation equation: \(\Delta y_t - \mu\) is ARMA. Without it, the forecast of inflation would converge to zero.</p>""")

Q(S, "R/functions_models.R", "select_arima <- function", 'aic = aic, bic = bic, lb_p = lb[["p"]]))', 4,
  "The selection grid",
  r"""<p>How many models are estimated per block and driver form? How are AIC and BIC computed, and what is stored for each model?</p>""",
  r"""<p>\(p = 0..3\), \(q = 0..2\) (<code>max.p</code>, <code>max.q</code>): 12 ARIMA(p,1,q) with drift per driver form, each with the block's dummies. \(AIC = -2\ell + 2k\), \(BIC = -2\ell + k\ln n\), with \(k\) = number of coefficients + 1 (the variance of the shocks) and \(n\) = <code>fit$nobs</code>. One row per model: p, q, driver form, AIC, BIC and the Ljung-Box p-value of the residuals (8 lags = two years, <code>fitdf = p + q</code>), stacked with <code>rbind()</code>. BIC chooses the orders and the driver form together, on the same sample. No seasonal term: the series are already adjusted.</p>""")

Q(S, "R/functions_models.R", "# suppressWarnings: the optimizer", 'if (inherits(fit, "try-error")) next', 0,
  "try() and suppressWarnings",
  r"""<p>Why <code>try(..., silent = TRUE)</code>, <code>inherits(fit, "try-error")</code> and <code>suppressWarnings()</code>?</p>""",
  r"""<p>Some combinations (e.g. ARMA(3,2)) can fail to converge or have non-stationary AR parts. <code>try()</code> catches the error: instead of stopping the whole loop it returns an object of class <code>"try-error"</code> (<code>silent = TRUE</code>: no message printed). <code>inherits()</code> detects it and <code>next</code> skips that model. <code>suppressWarnings</code>: while searching, the optimiser may try a negative variance, which produces "NaNs produced" warnings from <code>log(s2)</code>; the final estimates are not affected (we checked the results are identical).</p>""")

Q(S, "R/functions_models.R", "make_xreg <- function", "ncol(X) == 0", 2,
  "make_xreg()",
  r"""<p>What does <code>make_xreg(data, c("strong_franc"), "hicp_ea", "sum4")</code> return? What do <code>substr(form, 1, 3)</code> and <code>substring(form, 4)</code> do?</p>""",
  r"""<p><code>substr(form, 1, 3)</code> is the type ("lag" or "sum"), <code>substring(form, 4)</code> everything from the 4th character, the number of lags: "sum4" → 4, "lag2" → 2. The lag columns <code>hicp_ea_l1</code>..<code>hicp_ea_l4</code> are taken; with "sum" they are replaced by one column <code>driver_sum</code> = their row sum (<code>rowSums()</code>). Result: a matrix with two columns, the cumulated strong-franc dummy and <code>driver_sum</code>. With no dummies and form "none", the matrix has 0 columns and <code>NULL</code> is returned (no regressors).</p>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "block_dummies            <- list()", "block_dummies_no_outlier[[b]] <- c(", 3,
  "Dummies as cumulated sums",
  r"""<p>Why does the dummy enter as <code>cumsum(...)</code>? What is the difference between the period dummy and an impulse dummy, in growth and in levels?</p>""",
  r"""<p>The regressors enter in levels and <code>arima()</code> differences them. \(\Delta\,\text{cumsum}(D)_t = D_t\), so after differencing the dummy is 1 in its period and 0 outside: \(\Delta y_t = \mu + \delta D_t + \dots\)</p>
<ul><li>Period dummy (strong franc 2009Q1–2016Q4): growth is \(\delta\) lower in every quarter of the period; in levels a gradually accumulating shift.</li>
<li>Impulse dummy (from = to, one quarter): growth jumps once; in levels a permanent level shift, exactly what X-13 detects.</li></ul>
<p>We also build the list without impulse dummies to show what they change.</p>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "block_driver <- c(", 'dom_xrent = c("none"', 0,
  "Driver forms",
  r"""<p>Why does imported goods only have "none" and "lag1"? Why only lagged values of the drivers, never the current quarter?</p>""",
  r"""<p>Euro-area goods prices start in 1999Q4 (with the backcast), so only one lag is available for the first quarter of the sample (2000Q1); more lags would shorten the sample and make BIC incomparable.</p>
<p>Lagged values only: at the forecast origin \(T\), the driver is known up to \(T\), so for \(h = 1\) the regressor \(x_T\) is observed. A contemporaneous driver would itself have to be forecast for every quarter, adding uncertainty.</p>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "ok   <- arima_grid[arima_grid$lb_p >= 0.05, ]", "best <- rbind(best, g[which.min(g$bic), ])", 2,
  "The selection rule",
  r"""<p>State the rule. Why BIC rather than AIC? Why filter on Ljung-Box first?</p>""",
  r"""<p>Lowest BIC among the models whose residuals show no autocorrelation (Ljung-Box p ≥ 0.05). BIC (\(-2\log L + k\log n\)) penalises extra parameters more than AIC (\(2k\)), so it favours parsimonious models, which usually forecast better out of sample, and it is consistent (selects the true order as \(n\to\infty\)). A model with autocorrelated residuals leaves predictable information unused, so it is excluded first. Result: rents (3,1,0) + mortgage lags 1–2; imported (2,1,0) + goods lag 1; domestic (1,1,0) + HICP sum4.</p>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "outlier_check <- NULL", "jb_p = jarque_bera(residuals(fit))", 3,
  "Why the outlier dummies",
  r"""<p>What does this loop compare, and what is the argument for including the impulse dummies?</p>""",
  r"""<p>For each block, the chosen model (same driver form) without and with the impulse dummy, and the Jarque-Bera p-value of its residuals (our <code>jarque_bera()</code>: \(JB = n\big(S^2/6 + (K-3)^2/24\big) \sim \chi^2(2)\), H0: normal, skewness 0 and kurtosis 3). Without dummies normality is rejected in all three blocks (p ≤ 0.02), each time because of one extreme quarter that X-13 also flags as a level shift. Following the lecture (section 2.2.4, irregular component: outliers handled with dummies), we add an impulse dummy. With it: p = 0.43 imported, 0.049 rents, 0.037 domestic. The BIC gain is partly mechanical; the reason is normality, and the dummies are zero in the forecast.</p>""")


# ---------------------------------------------------------------------------
S = "8. ARIMA estimation (functions_models.R)"

Q(S, "R/functions_models.R", "fit_arima <- function", "colnames(dummy_growth)[ncol(dummy_growth)] <- name", 2,
  "fit_arima(): dummies",
  r"""<p>What is the difference between the column added to <code>xreg</code> and the column added to <code>dummy_growth</code>? Why <code>if (sum(D) == 0) next</code>?</p>""",
  r"""<p><code>xreg</code> gets <code>cumsum(D)</code> (the dummy in levels, which <code>arima()</code> differences); <code>dummy_growth</code> keeps \(D_t\) itself, the dummy in growth, needed later to remove the dummy effect from observed inflation in <code>arima_forecast()</code>.</p>
<p><code>sum(D) == 0</code>: in the recursive evaluation the early origins (e.g. 2012Q4) end before the 2023Q1 dummy. A column of zeros cannot be estimated (singular regressors), so a dummy whose period is not in the sample is skipped (<code>next</code>).</p>""")

Q(S, "R/functions_models.R", "# Driver: lagged levels (or their sum)", "xreg <- cbind(xreg, driver_levels)", 1,
  "fit_arima(): driver",
  r"""<p>For the rent spec, which columns are added? And for domestic goods? What do they become after differencing?</p>""",
  r"""<p>Rents (<code>driver_lags = 2</code>): <code>mortgage_rate_l1</code>, <code>mortgage_rate_l2</code>, renamed <code>driver_l1</code>, <code>driver_l2</code>; after differencing \(\Delta m_{t-1}, \Delta m_{t-2}\).</p>
<p>Domestic (<code>driver_sum = 4</code>): the four lags of the HICP summed into one column <code>driver_l1</code>; after differencing \(h_{t-1} - h_{t-5}\), the y-y euro-area inflation of the previous quarter. The common names <code>driver_l...</code> let <code>arima_coefs()</code> find the driver coefficients by name (<code>cf[colnames(fit$driver_levels)]</code>), whatever the block.</p>""")

Q(S, "R/functions_models.R", "# do.call() writes the data itself", 'fit <- do.call(arima, c(args, method = "CSS"))', 0,
  "Estimation method",
  r"""<p>How is the model estimated, and when is CSS used? Why <code>do.call()</code>?</p>""",
  r"""<p>Default of <code>arima()</code>: exact maximum likelihood (Kalman filter), with conditional sum of squares (CSS) for the starting values. If ML fails to converge (can happen in the short samples of the early recursive origins), <code>try()</code> catches the error and we estimate again with CSS alone, which minimises the sum of squared residuals conditional on the first observations.</p>
<p><code>do.call(arima, args)</code> puts the data themselves into the stored call <code>fit$call</code>; <code>predict()</code> re-evaluates that call to rebuild the regressors, which is needed for the check in 04 section 4. No seasonal part: the series are seasonally adjusted.</p>""")

Q(S, "R/functions_models.R", "# Kept for the forecast", "fit$driver_path <- if", 2,
  "What fit_arima() stores",
  r"""<p>What extra items are stored in the fit, and what is <code>fit$driver_x</code>?</p>""",
  r"""<p><code>dummy_growth</code> (\(D_t\) columns), and for the driver: <code>driver_x</code> = the level \(x_t\) for \(t = 1..n\), <code>driver_levels</code> = the regressor matrix, <code>driver_K</code> (number of lagged levels), <code>driver_sum</code> (TRUE if summed) and <code>driver_path</code> ("level" by default). <code>driver_x</code> = <code>data[[spec$driver]]</code>, the level \(x_t\) in the same quarters as \(y\), so it holds \(x_1..x_n\); <code>driver_future()</code> starts from its last value \(x_T\). <code>driver_path</code> is "level" when the spec does not set it. Everything the forecast functions need travels with the fit.</p>""")

Q(S, "R/functions_models.R", "driver_future <- function", "colnames(out) <- colnames(fit$driver_levels)", 2,
  "driver_future()",
  r"""<p>For rents (K = 2, path "level"), what are the two regressors at \(h = 1\) and \(h = 2\)? And for domestic goods with path "mean"?</p>""",
  r"""<p>Row \(j\), column \(k\) is \(x_{T+j-k}\). Rents: \(h=1\): \(x_T, x_{T-1}\) (both observed); \(h=2\): \(x_{T+1}, x_T\) with \(x_{T+1} = x_T\) (held). So \(\Delta m_{T+1}\) enters only through the observed lag at \(h=1,2\), and from \(h = 3\) the driver contribution is zero.</p>
<p>Domestic ("mean"): future levels \(x_T + g\,(idx - n)\), \(g\) = average quarterly change of the HICP over the sample (about 0.55 %, 2.2 % a year), then the four lags are summed. So after the observed lags run out, the driver term is \(b \times 4g\): euro-area inflation at its historical average.</p>""")

Q(S, "R/functions_models.R", "arima_newxreg <- function", "driver_future(fit, h))", 2,
  "Regressors for predict()",
  r"""<p>Why does each cumulated dummy stay at <code>sum(D[, j])</code> over the forecast?</p>""",
  r"""<p>The regressor in levels is <code>cumsum(D)</code>; its last value is <code>sum(D)</code>. Keeping it constant means its change is zero, i.e. \(D = 0\) in growth over the forecast: the dummy periods do not repeat, but the level shifts already in the data stay. The drift continues as \(n+1, \dots, n+h\) (growth \(\mu\) each quarter). This function is only used to compare our forecast with <code>predict()</code>.</p>""")

Q(S, "R/functions_models.R", "arima_coefs <- function", "list(a = unname(a)", 1,
  "arima_coefs()",
  r"""<p>What does <code>fit$arma[1]</code> contain, and how is the list returned by this function used?</p>""",
  r"""<p><code>fit$arma</code> is the vector (p, q, P, Q, period, d, D) of <code>arima()</code>, so <code>arma[1]</code> = p, <code>arma[2]</code> = q. The function picks the AR coefficients \(a\), MA coefficients \(m\), the drift \(\mu\), the dummy effects \(\delta\) (in the order of <code>dummy_growth</code>) and the driver effects \(\beta\), by name. <code>unname()</code> drops the names. <code>arima_forecast()</code> uses them to write the forecast recursion in the notation of the doc.</p>""")


# ---------------------------------------------------------------------------
S = "9. Oil ECM"

Q(S, "R/functions_models.R", "fit_ecm <- function", "oil = oil, brent = brent, usd = usd)", 1,
  "fit_ecm(): two steps",
  r"""<p>Describe the two Engle-Granger steps. What do <code>c(NA, diff(oil))</code> and <code>lag_k()</code> do, and what is <code>ect_l1</code>?</p>""",
  r"""<p>Step 1, long run: \(oil_t = b_0 + b_1 brent_t + b_2 usd_t + \zeta t + z_t\) by OLS; \(z_t\) (<code>ect</code>) is the deviation from equilibrium.</p>
<p>Step 2, short run by OLS on differences:</p>
\[\Delta oil_t = c + \alpha z_{t-1} + \lambda_b \Delta brent_t + \lambda_s \Delta usd_t + \phi \Delta oil_{t-1} + \lambda_{b1}\Delta brent_{t-1} + \lambda_{s1}\Delta usd_{t-1} + e_t\]
<p><code>c(NA, diff(oil))</code> keeps the differences aligned with the levels (the first quarter has no change). <code>lag_k(x)</code> (our helper in <code>functions_data.R</code>) shifts a vector by one quarter, with <code>NA</code> first. <code>ect_l1</code> = \(z_{t-1}\). <code>lm()</code> drops the rows with <code>NA</code> (the first two). Everything the forecast needs is returned (both fits, the gap, \(n\) and the three series).</p>""")

Q(S, "scripts/04_model_estimation.qmd", "# Step 1: long-run relation", "summary(ecm$sr)$r.squared", 0,
  "Interpreting the ECM",
  r"""<p>Interpret \(\alpha = -0.45\). What is the half-life of a deviation? Compare short-run and long-run pass-through of Brent.</p>""",
  r"""<p>\(\alpha &lt; 0\) and significant (t = −5.2): if oil products are above their long-run level, they fall back; 45 % of a gap is closed each quarter. Half-life: \((1-0.45)^k = 0.5 \Rightarrow k = \ln 0.5/\ln 0.55 \approx 1.2\) quarters.</p>
<p>Pass-through is fast: within the same quarter 0.30 for Brent (0.49 for USD), against long-run elasticities 0.42 (0.60). \(R^2 = 0.83\); residuals: Ljung-Box p = 0.45, ARCH p = 0.36, JB p = 0.35. Lagged terms are not significant but kept for a symmetric lag structure (BIC chose 1 lag).</p>""")

Q(S, "R/functions_forecast.R", "ecm_forecast <- function", "usd_prev   <- usd_fc[j]", 2,
  "ecm_forecast(): the recursion",
  r"""<p>Walk through one iteration of the loop. Why does <code>ect_now</code> use <code>(n + j)</code>?</p>""",
  r"""<p>For quarter \(T+j\): driver changes from the given paths (\(\Delta brent = brent^{fc}_j - brent_{prev}\)); short-run equation gives \(\Delta oil_{T+j}\) (future shock = 0, its expectation); level \(oil_{T+j} = oil_{T+j-1} + \Delta oil_{T+j}\); new gap \(z_{T+j} = oil_{T+j} - b_0 - b_1 brent_{T+j} - b_2 usd_{T+j} - \zeta (T+j)\). Then all "previous" values move one quarter forward.</p>
<p>The trend continues beyond the sample: observation \(n+j\). So the long-run oil level keeps rising by 0.41 % per quarter, and with Brent and USD constant, oil inflation converges to about 1.6 % per year.</p>""")

Q(S, "R/functions_forecast.R", "random_walk <- function", "random_walk <- function", 0,
  "Random-walk drivers",
  r"""<p>What does <code>random_walk()</code> return and what does it imply for the oil forecast?</p>""",
  r"""<p>A vector of length \(h\) with the last observed log level repeated (<code>rep()</code>): Brent and CHF/USD are held at their last value (random walk without drift, the standard no-change forecast for asset prices). So \(\Delta brent = 0\) over the horizon; the oil forecast only reflects the lagged effects and the error correction of past moves, then the trend. The ECM forecast is therefore conditional on this assumption; the scenario in 06 changes it.</p>""")


# ---------------------------------------------------------------------------
S = "10. Forecast functions (functions_forecast.R)"

Q(S, "R/functions_forecast.R", "arima_forecast <- function", "driver_fut  <- contrib[n - 1 + 1:h]", 1,
  "arima_forecast(): dummies and driver",
  r"""<p>What are <code>dummy_effect</code>, <code>driver_hist</code> and <code>driver_fut</code>? Why <code>dummy_growth[-1, ]</code>, and why does <code>contrib</code> have \(n+h-1\) values?</p>""",
  r"""<p><code>dummy_effect</code> = \(\delta' D_t\), the effect of the dummies on observed inflation (matrix product of the \(D\) columns and their coefficients). <code>diff(y)</code> has \(n-1\) values (\(t = 2..n\)), while the dummies have \(n\) rows (\(t = 1..n\)); dropping the first row aligns them with <code>diff(y)</code>.</p>
<p>Driver: the observed regressor rows (\(n\)) and the future ones from <code>driver_future()</code> (\(h\)) are stacked with <code>rbind()</code>; <code>diff()</code> of the \(n+h\) rows gives \(n+h-1\) changes, times \(\beta\) = the driver contribution to inflation. The first \(n-1\) (<code>driver_hist</code>) are in the sample, the last \(h\) (<code>driver_fut</code>) in the forecast. Without dummies or driver they stay at zero.</p>""")

Q(S, "R/functions_forecast.R", "# 1. Observed ARMA part and residuals", "y[n] + cumsum(dy)", 0,
  "arima_forecast(): the recursion",
  r"""<p>Explain the loop and the last two lines. Why does the MA term use observed residuals for \(h = 1\)? Why are \(h\) zeros appended to <code>x</code> and <code>e</code>?</p>""",
  r"""<p>Optimal forecast (doc 3.2): \(\hat x_{T+j} = \sum_i a_i \hat x_{T+j-i} + \sum_k m_k \hat\varepsilon_{T+j-k}\), where past \(x\) and \(\varepsilon\) are observed and future \(\varepsilon\) have expectation 0. So for \(h = 1\) the MA term uses \(\varepsilon_T\) (known), from \(h = q+1\) on the MA part disappears.</p>
<p>Then \(\widehat{\Delta y}_{T+j} = \hat x_{T+j} + \mu + \text{driver\_fut}_j\) (dummies 0), and the log level \(\hat y_{T+h} = y_T + \sum_{j\le h}\widehat{\Delta y}_{T+j}\) (<code>cumsum()</code>).</p>
<p>The zeros: for <code>e</code> they are the future shocks, set to their expectation 0; for <code>x</code> they are empty places that the loop fills, so that <code>x[t - i]</code> reads observed values or earlier forecasts with the same index. <code>residuals(fit)[-1]</code> aligns the residuals with <code>diff(y)</code>. <code>m</code> = number of observed values, so <code>t = m + j</code> is the position of \(T+j\).</p>""")

Q(S, "R/functions_forecast.R", "yoy_forecast <- function", "for (j in 1:h) out[j] <- y_all[n + j] - y_all[n + j - 4]", 1,
  "yoy_forecast()",
  r"""<p>What does <code>y_all[n + j - 4]</code> select? When is it observed and when is it a forecast?</p>""",
  r"""<p><code>y_all</code> = observed log levels followed by the forecast ones; position \(n + j\) is \(T+j\). <code>y_all[n + j - 4]</code> is the level four quarters before the target: for \(j \le 4\) an observed level (position \(\le n\)), afterwards a forecast level. Result: forecast y-y inflation \(\hat y_{T+j} - y_{T+j-4}\) for \(j = 1..h\). Used for the benchmarks and the block forecasts in 05 and 06.</p>""")

Q(S, "R/functions_forecast.R", "aggregate_headline <- function", "level$cpi[t] <- level$cpi[base] * link / sum(w)", 1,
  "Chain-linked aggregation",
  r"""<p>Write the aggregation formula. Why can we not simply take the weighted average of the block inflation rates?</p>""",
  r"""\[P^{cpi}_t = P^{cpi}_{Q4,\,y-1} \cdot \frac{\sum_i w_i\, P^i_t / P^i_{Q4,\,y-1}}{\sum_i w_i}\]
<p>As the BFS, we chain every year: within a year, headline is the weighted mean of the block ratios to the previous Q4 (the quarter containing December), times the headline level of that Q4. <code>base</code> is the position of Q4 of the previous year in <code>dates</code>: observed (first year) or forecast (later years). The loop runs in date order, so a forecast Q4 is computed before it is used as base. A weighted mean of y-y block inflation rates would only be approximately right, because the y-y change spans two baskets and block price levels have drifted apart since the base. Forecast levels are \(e^{y/100}\). We check in 04 that this rebuilds published headline almost exactly.</p>""")

Q(S, "R/functions_forecast.R", "# y-y inflation: compared with the level four quarters earlier", "y[n + 1:h] - y[n + 1:h - 4]", 0,
  "From headline level to y-y inflation",
  r"""<p>What does <code>y[n + 1:h - 4]</code> select? Careful with operator precedence. When is the lagged level observed?</p>""",
  r"""<p><code>y</code> = 100 × log of the headline level, observed (positions \(1..n\)) and forecast (\(n+1..n+h\)). In R, <code>:</code> binds tighter than <code>+</code> and <code>-</code>, so <code>n + 1:h - 4</code> = <code>n + (1:h) - 4</code>: positions \(n-3, \dots, n+h-4\), the levels four quarters before each target. For \(h \le 4\) they are observed, afterwards our forecast. Result: \(\pi_{T+h} = 100\log P_{T+h} - 100\log P_{T+h-4}\), headline y-y inflation in %.</p>""")

Q(S, "R/functions_forecast.R", "fit_blocks <- function", "list(adj = adj, ecm = ecm, arima = arima_fits)", 1,
  "fit_blocks()",
  r"""<p>What happens in <code>fit_blocks()</code>? Note which series are seasonally adjusted.</p>""",
  r"""<p>X-13 on each of the four block indices (sample = <code>hist</code>, seasonal component forecast \(H\) quarters ahead). Then the ECM on adjusted oil products with Brent and CHF/USD as they are (not seasonal), and <code>fit_arima()</code> on the adjusted rents, imported and domestic series with their specs. It is the single estimation function used in 04, 05 (at every origin) and 06, so the three notebooks always estimate exactly the same models.</p>""")

Q(S, "R/functions_forecast.R", "forecast_point <- function", "list(dates = fc_dates", 1,
  "forecast_point()",
  r"""<p>Explain the steps. Why is <code>sf_fc</code> added back? Why are the fits returned?</p>""",
  r"""<p>Forecast dates = the \(H\) quarters after the last date. Models: <code>fit_blocks()</code>. Oil: <code>ecm_forecast()</code> with random-walk Brent and USD; other blocks: <code>arima_forecast()</code>. Our target, published headline y-y inflation, is not seasonally adjusted, so the X-13 seasonal component forecast is added back to each block's log level before aggregating. Then <code>aggregate_headline()</code> with the latest weights.</p>
<p>The fits are returned with the forecast: 06 reuses the ECM and the X-13 seasonal component of oil for the oil scenario, without estimating the models again. 05 only uses <code>headline</code> and <code>blocks</code>.</p>""")


# ---------------------------------------------------------------------------
S = "11. Estimation checks (04)"

Q(S, "scripts/04_model_estimation.qmd", "arima_table <- NULL", "t_stat = coef(fit) / se))", 0,
  "Standard errors",
  r"""<p>Where do the standard errors come from?</p>""",
  r"""<p><code>fit$var.coef</code> is the estimated covariance matrix of the ML estimates (inverse of the Hessian of the log-likelihood). Its diagonal holds the variances; the square root gives the standard errors and \(t = \hat\beta/se\) (asymptotically normal, |t| > 1.96 = significant at 5 %).</p>""")

Q(S, "scripts/04_model_estimation.qmd", "diagnostics <- NULL", "arch_p        = ljung_box(e^2, 4)", 1,
  "Residual diagnostics",
  r"""<p>Explain the three tests. Why <code>fitdf = k</code> for Ljung-Box but not for the ARCH test? What are the results?</p>""",
  r"""<ul>
<li>Ljung-Box, 8 lags: H0 no autocorrelation; \(\chi^2(8 - k)\) because \(k = p + q\) ARMA coefficients were estimated to make the residuals white.</li>
<li>Jarque-Bera (<code>jarque_bera()</code>): H0 normal (skewness 0, kurtosis 3), \(\chi^2(2)\).</li>
<li>ARCH: Ljung-Box on the squared residuals (McLeod-Li), 4 lags: H0 constant variance. The ARMA coefficients do not fit the squares, so no df correction.</li>
</ul>
<p>Results: no autocorrelation (p = 0.88, 0.11, 0.24), no ARCH (p ≥ 0.19), normal for imported (0.43), at the limit for rents (0.049, skewness 0.58) and domestic (0.037, kurtosis 4.10). The density forecast does not rely on these residuals.</p>""")

Q(S, None, "", "", 0,
  "Interpreting the rent coefficients",
  r"""<p>The rent model gives \(b_1 = 0.97\), \(b_2 = 0.72\), drift 0.39. Interpret these numbers. Are they plausible given the law?</p>""",
  r"""<p>A rise of 1 pp in the mortgage rate raises rent inflation by 0.97 pp in the next quarter and 0.72 pp in the one after (t = 6.8 and 5.0): about 1.7 % on the rent level directly, spread further over time by the AR terms. The law (Art. 13 VMWG) allows +3 % rent per +0.25 pp, i.e. up to 12 % per pp, but only for tenants whose landlord applies it, at notice dates, and the index covers all rents (also those not adjusted). So a smaller, delayed effect is plausible. The drift: rents grow 0.39 % per quarter (about 1.6 % per year) at a constant mortgage rate.</p>""")

Q(S, "scripts/04_model_estimation.qmd", "check <- NULL", "check  <- rbind(check", 2,
  "Checking our forecast code",
  r"""<p>What is checked here and why is it important for the oral?</p>""",
  r"""<p>We forecast with our own loop (<code>arima_forecast()</code>), not with a package. To make sure it implements the optimal forecast correctly, we compare it with R's <code>predict()</code> on the same fits (with the future regressors from <code>arima_newxreg()</code>). The largest difference is about \(10^{-13}\), rounding error. So our code is correct and we know exactly what it does; it is also the code that allows the oil scenario and the dummies/drivers in the forecast.</p>""")

Q(S, "scripts/04_model_estimation.qmd", "rebuilt <- rep(NA, n)", "rebuilt[t] <- rebuilt[base] * link / wsum", 1,
  "Re-aggregation check",
  r"""<p>What does this check show, and what are the results?</p>""",
  r"""<p>We rebuild headline CPI from the four observed blocks with each year's weights, linked at Q4 of the previous year (the same formula as <code>aggregate_headline()</code>), starting from the published level just before the first link, and compare y-y inflation with the published one. Mean absolute gap 0.016 pp, largest 0.14 pp (2009Q3), from linking at the Q4 average instead of December and from rounding. So forecasting the blocks and aggregating them gives a valid headline forecast.</p>""")


# ---------------------------------------------------------------------------
S = "12. Recursive forecasts (05)"

Q(S, "scripts/05_evaluation.qmd", "origins <- which(", "length(origins)", 0,
  "Forecast origins",
  r"""<p>How many origins are there and why must the origin be before <code>max(q$date)</code>? Why does the number of evaluated forecasts fall from 55 at \(h=1\) to 44 at \(h=12\)?</p>""",
  r"""<p>Origins 2012Q4 to 2026Q2: 55. The last quarter (2026Q3) is excluded because none of its forecasts has an observed outcome yet. At horizon \(h\), a forecast from origin \(t\) can be evaluated only if \(t + h \le\) 2026Q3, so the last \(h-1\) origins drop out: 55 at \(h=1\), 44 at \(h=12\).</p>""")

Q(S, "scripts/05_evaluation.qmd", "recursive <- NULL", "fc   <- forecast_point(hist, H, arima_specs)", 0,
  "The expanding window",
  r"""<p>What is done at each origin? Is this a real-time evaluation?</p>""",
  r"""<p>Expanding window: <code>hist = q[1:t, ]</code>, data from 2000Q1 to the origin only. At each origin we redo everything: X-13 adjustment, estimation of the four block models and the benchmarks, 12-step forecasts, seasonal component added back, aggregation. Nothing after \(t\) is used (pseudo out-of-sample). It is not fully real-time: we use today's vintage of the data, not the data published at the time; CPI revisions are small, so the difference is minor. Model choice (orders, drivers) was made on the full sample, which favours our model slightly.</p>""")

Q(S, "scripts/05_evaluation.qmd", "adj      <- x13_adjust(hist$cpi_total", "mean  = mean(hist$pi_cpi, na.rm = TRUE),", 0,
  "The four benchmarks",
  r"""<p>Describe the four benchmarks and what each comparison tells us.</p>""",
  r"""<ul>
<li><b>arima</b>: ARIMA(0,1,1) with drift on X-13-adjusted headline CPI (lowest BIC), seasonal part added back. Tests whether disaggregating into blocks adds value.</li>
<li><b>ar1</b>: AR(1) on quarterly headline inflation (ARIMA(1,1,0) with drift), the standard simple benchmark for inflation.</li>
<li><b>rw</b>: y-y inflation stays at its last value at every horizon (naive).</li>
<li><b>mean</b>: historical mean of y-y inflation up to the origin (white-noise benchmark of the course); \(1 - \text{MSFE ratio}\) against it is the predictive \(R^2\).</li>
</ul>""")

Q(S, "scripts/05_evaluation.qmd", "evaluated <- recursive[!is.na(recursive$actual), ]", "if (length(earlier) == 1) evaluated$error_lag[i]", 1,
  "Errors and the lagged error",
  r"""<p>How is the error defined? What is <code>error_lag</code> and how does the loop find it?</p>""",
  r"""<p>\(e_{t+h|t} = \pi_{t+h} - \hat\pi_{t+h|t}\) (actual minus forecast; positive = we under-predicted).</p>
<p>For the strong-efficiency test we need the last forecast error known at origin \(t\). For horizon \(h\), that is the error of the forecast made \(h\) quarters earlier (origin \(t-h\)), whose target is \(t\) itself, so its outcome is observed at \(t\). The loop looks, for each row, for the row with the same \(h\) whose <code>target</code> equals this row's <code>origin</code>. For the first \(h\) origins this forecast does not exist and <code>error_lag</code> stays <code>NA</code>.</p>""")

Q(S, "scripts/05_evaluation.qmd", 'start <- unique(recursive[, c("origin", "pi_origin")])', "value = start$pi_origin, panel = panel))", 1,
  "Spaghetti chart",
  r"""<p>Why are the <code>start</code> rows added to the paths? What does the chart show?</p>""",
  r"""<p>Each forecast path starts at \(h = 1\); adding the inflation observed at the origin as the first point makes each line start on the black outcome line, so one sees where each forecast departs. The chart shows that the forecasts follow the outcome over the first quarters, then converge to the long-run inflation implied by the drifts and drivers, and do not anticipate large shocks (end of the EUR/CHF floor 2015, COVID 2020, the 2021–2023 surge); after each shock new forecasts adjust quickly.</p>""")


# ---------------------------------------------------------------------------
S = "13. Absolute standards (05, functions_evaluation.R)"

Q(S, "scripts/05_evaluation.qmd", "mz     <- lm(actual ~ model", "t_weak   <- weak_efficiency", 0,
  "Mincer-Zarnowitz and unbiasedness",
  r"""<p>Write the MZ regression and the restriction matrices passed to <code>wald_hac()</code>. What does the unbiasedness regression look like?</p>""",
  r"""<p>MZ: \(\pi_{t+h} = a + b\,\hat\pi_{t+h|t} + u\); H0: \(a = 0, b = 1\) (unbiased and efficient jointly). \(R = I_2\), \(r = (0, 1)'\).</p>
<p>Unbiasedness: \(e_{t+h|t} = \tau + u\); H0: \(\tau = 0\); \(R = 1\), \(r = 0\).</p>
<p>Strong efficiency: \(e = \beta_0 + \beta_1 \hat\pi + \beta_2 \pi_t + \beta_3 \Delta_4 brent_t + \beta_4 e_{t|t-h} + u\), H0: all five \(\beta = 0\): \(R = I_5\), \(r = 0\). All with Newey-West standard errors (\(h-1\) lags).</p>""")

Q(S, "R/functions_evaluation.R", "newey_west <- function", "XtX_inv %*% S %*% XtX_inv * n / (n - k)", 1,
  "Newey-West by hand",
  r"""<p>Write the formula implemented here. What do the two loops compute?</p>""",
  r"""\[\hat V = (X'X)^{-1}\hat S(X'X)^{-1}\frac{n}{n-k},\quad \hat S = \sum_t u_t^2 x_t x_t' + \sum_{j=1}^{L} w_j \sum_t u_t u_{t-j}(x_t x_{t-j}' + x_{t-j}x_t'),\quad w_j = 1 - \tfrac{j}{L+1}\]
<p>First loop: the lag-0 term \(\sum_t u_t^2 x_t x_t'\) (White), with <code>X[t, ] %*% t(X[t, ])</code> = the \(k \times k\) outer product \(x_t x_t'\). Second loop, for each lag \(j\): <code>cross</code> = \(u_t u_{t-j} x_t x_{t-j}'\), and <code>cross + t(cross)</code> adds both orders so that \(\hat S\) stays symmetric. Bartlett weights decline with the lag and guarantee a positive semi-definite matrix. \(n/(n-k)\) is a small-sample correction.</p>""")

Q(S, None, "", "", 0,
  "Why h − 1 lags?",
  r"""<p>Why are \(h\)-step forecast errors autocorrelated, and why exactly up to lag \(h-1\)?</p>""",
  r"""<p>An \(h\)-step error depends on the shocks between the origin and the target: \(e_{t+h|t} = \varepsilon_{t+h} + \psi_1\varepsilon_{t+h-1} + \dots + \psi_{h-1}\varepsilon_{t+1}\), an MA(\(h-1\)). Two consecutive \(h\)-step errors (origins \(t\) and \(t+1\)) share \(h-1\) shocks, so they are correlated; errors \(h\) or more quarters apart share none. So for an optimal forecast the errors are at most MA(\(h-1\)), and the HAC covariance needs \(h-1\) lags. OLS standard errors would be too small and the tests would reject too often.</p>""")

Q(S, "R/functions_evaluation.R", "wald_hac <- function", "c(stat = stat, p = pchisq", 1,
  "Wald test",
  r"""<p>Write the Wald statistic and its distribution.</p>""",
  r"""\[W = (R\hat\beta - r)'\,(R\hat V R')^{-1}\,(R\hat\beta - r) \;\sim\; \chi^2(q)\]
<p>\(q\) = number of restrictions = <code>nrow(R)</code>, \(\hat V\) = Newey-West covariance with \(h-1\) lags. Large \(W\) = the estimates are far from H0 relative to their uncertainty. p-value = upper tail of the \(\chi^2\), <code>pchisq(..., lower.tail = FALSE)</code>.</p>""")

Q(S, "scripts/05_evaluation.qmd", "unbiased_t      = sign", "unbiased_t      = sign", 0,
  "The unbiasedness t",
  r"""<p>Why <code>sign(mean(d$error)) * sqrt(stat)</code>?</p>""",
  r"""<p>With a single restriction, the Wald statistic is the square of the t-statistic: \(W = t^2 = (\hat\tau/se_{HAC})^2\). Taking the square root and the sign of the mean error gives back the HAC t-statistic, which tells the direction of the bias (positive = we under-predict on average). Same p-value.</p>""")

Q(S, "scripts/05_evaluation.qmd", "strong <- lm(", "strong <- lm(", 0,
  "Strong efficiency",
  r"""<p>What is the information set \(\Omega_t\) and why does strong efficiency imply weak efficiency here? Interpret the results.</p>""",
  r"""<p>\(\Omega_t\): constant, the forecast itself, inflation at the origin, the y-y change of Brent at the origin and the last forecast error known at the origin. If the forecast is efficient, nothing known at \(t\) predicts the error: all \(\beta = 0\). \(\Omega_t\) contains the past errors (the weak-efficiency information set), so passing it implies weak efficiency for that information.</p>
<p>Results: not rejected at \(h\) = 1, 4, 5, 7, 8; rejected at the other horizons: information available at the origin could still improve the forecasts. The test loses the first \(h\) origins (54 forecasts at \(h=1\), 32 at \(h=12\)).</p>""")

Q(S, "R/functions_evaluation.R", "ljung_box <- function", "c(stat = Q, p = pchisq(Q, df = m - fitdf", 1,
  "Ljung-Box by hand",
  r"""<p>Write the statistic. What does <code>fitdf</code> do? Where do we use this function?</p>""",
  r"""\[Q = T(T+2)\sum_{k=1}^{m}\frac{\hat\rho_k^2}{T-k} \;\sim\; \chi^2(m - \text{fitdf}),\qquad \hat\rho_k = \frac{\sum_{t}(x_t-\bar x)(x_{t-k}-\bar x)}{\sum_t (x_t-\bar x)^2}\]
<p>(course eq. 21). H0: no autocorrelation up to lag \(m\). <code>fitdf</code> = number of estimated ARMA coefficients when \(x\) are model residuals; they use up degrees of freedom. Used in model selection (03), residual checks and ARCH (04), and weak efficiency (05). It gives the same results as <code>Box.test(type = "Ljung")</code>.</p>""")

Q(S, "R/functions_evaluation.R", "weak_efficiency <- function", "ljung_box(residuals(fit), h - 1 + lags, fitdf = h - 1)", 1,
  "Weak efficiency",
  r"""<p>Explain the procedure for \(h = 1\) and \(h &gt; 1\). Why <code>h - 1 + lags</code> lags with <code>fitdf = h - 1</code>?</p>""",
  r"""<p>Weak efficiency (course 3.1.1 II): \(h\)-step errors of an optimal forecast are at most MA(\(h-1\)). For \(h = 1\) they must be white noise: Ljung-Box on the errors (4 lags). For \(h &gt; 1\): fit an MA(\(h-1\)) to the errors (ML, CSS if it fails, NA if both fail) and test that its residuals are white noise.</p>
<p>The test uses \(h-1+4\) lags and subtracts the \(h-1\) estimated MA coefficients, so it always has 4 degrees of freedom. Results: not rejected for \(h \le 3\) and \(h\) = 7, 10–12; rejected at 4–6, 8, 9 (persistent misses in 2021–2023).</p>""")

Q(S, "scripts/05_evaluation.qmd", "var_error       = mean((d$error", "rmse", 0,
  "Error variance by horizon",
  r"""<p>Why is the variance computed with \(1/P\)? What should the variance look like across horizons for an optimal forecast, and what do we find?</p>""",
  r"""<p>\(\hat\sigma_h^2 = \frac1P\sum (e - \bar e)^2\) as in the course formula for the out-of-sample density (population form). It is saved and used as the variance of the density forecast in 06.</p>
<p>For an optimal forecast the error variance does not decrease with \(h\): each extra quarter adds one more unknown shock (it converges to the unconditional variance). We find 0.10 at \(h=1\) rising to about 1.40 at two years, then roughly stable; the slight decline at the end comes from fewer observations (the latest origins drop out).</p>""")

Q(S, None, "", "", 0,
  "Summary of the absolute tests",
  r"""<p>Summarise the results of the absolute standards in four sentences, as you would to the professor.</p>""",
  r"""<p>The forecasts are unbiased at every horizon (mean error −0.13 to +0.10 pp, p ≥ 0.60). Mincer-Zarnowitz is not rejected up to ten quarters but rejected at 11 and 12; from \(h = 6\) the slope is negative, as long-horizon forecasts are close to the long-run level and carry little information about outcomes dominated by shocks. Strong efficiency is rejected at about half of the horizons, weak efficiency at medium horizons, consistent with the persistent misses during the 2021–2023 surge. The error variance rises up to two years and then stabilises, as expected.</p>""")


# ---------------------------------------------------------------------------
S = "14. Relative standards (05)"

Q(S, "scripts/05_evaluation.qmd", "relative <- NULL", 'dm_mafe_p    = dm_abs[["p"]]))', 2,
  "MSFE ratios",
  r"""<p>What is computed for each horizon and benchmark? How do you read an MSFE ratio of 0.62?</p>""",
  r"""<p>MSFE ratio = \(\frac{\frac1P\sum e^2_{model}}{\frac1P\sum e^2_{bench}}\), MAFE ratio with absolute errors, and the DM test for both losses. Below 1: our model is more accurate. 0.62 against the random walk at \(h = 1\) means our mean squared error is 38 % smaller. The bottom-up model is not nested in any benchmark, so the standard DM test applies (Clark-West would be for nested models).</p>""")

Q(S, "R/functions_evaluation.R", "dm_test <- function", "c(stat = stat, p = 2 * pnorm(-abs(stat)))", 1,
  "Diebold-Mariano by hand",
  r"""<p>Write the DM statistic. How is the long-run variance computed and why with \(h-1\) lags? How do you read a negative statistic?</p>""",
  r"""<p>Loss differential \(d_t = e^2_{1,t} - e^2_{2,t}\) (or absolute values). H0: \(E(d) = 0\), equal accuracy.</p>
\[DM = \frac{\bar d}{\sqrt{\widehat{lrv}/n}} \sim N(0,1),\qquad \widehat{lrv} = \hat\gamma_0 + 2\sum_{k=1}^{h-1}\Big(1-\frac{k}{h}\Big)\hat\gamma_k\]
<p>\(d_t\) inherits the MA(\(h-1\)) structure of the \(h\)-step errors, so its variance needs the autocovariances up to \(h-1\) (Bartlett weights, as Newey-West; they keep lrv positive). Negative DM = our losses are smaller = our model is more accurate. Two-sided p-value. We use the standard normal (no Harvey-Leybourne-Newbold correction).</p>""")

Q(S, None, "", "", 0,
  "Summary of the relative tests",
  r"""<p>Summarise how our model compares with each benchmark.</p>""",
  r"""<ul>
<li>Random walk: better at every horizon, gain growing from 38 % (\(h=1\)) to 59 % (\(h=12\)); significant at 5 % at \(h=1\) and from \(h=6\).</li>
<li>Mean: much better up to three quarters (ratios 0.08–0.46, significant), similar afterwards.</li>
<li>Headline ARIMA(0,1,1): better at every horizon (0.71–0.88 up to \(h=5\), 0.93–0.98 later); significant at 5 % only at \(h=1\).</li>
<li>AR(1): better at every horizon (0.76 at \(h=1\), 0.93–0.98 later); significant only at 10 % at \(h=1\).</li>
</ul>
<p>With about 50 forecasts the gains against direct headline models are mostly not significant; the bottom-up model also explains which blocks drive inflation and allows the oil scenario.</p>""")

Q(S, "scripts/05_evaluation.qmd", "cumulative_loss <- NULL", "cum_loss = cumsum(", 1,
  "Cumulative loss chart",
  r"""<p>What is plotted, how do you read the slope, and what does the chart tell us?</p>""",
  r"""<p>For \(h\) = 1, 4, 8: the running sum over target dates of \(d_t = e^2_{model} - e^2_{AR1}\), the DM loss differential. Rising = our model loses in that period, falling = it wins; the final value is \(P\) × the MSFE difference. Result: at \(h = 1\) we beat the AR(1) steadily; at 4 and 8 quarters we lose slowly until 2021 (peaks +2.7 and +2.2), then gain strongly in 2022–2024 when the oil and imported blocks picked up the surge. So our advantage at these horizons comes mainly from that episode.</p>""")


# ---------------------------------------------------------------------------
S = "15. Final forecast (06)"

Q(S, "scripts/06_forecasting.qmd", "point    <- forecast_point(q, H, arima_specs)", "forecast_blocks$headline <- point$headline", 0,
  "The point forecast",
  r"""<p>What is the headline forecast, and how do the blocks explain its path?</p>""",
  r"""<p>0.92 % in 2026Q4, 0.93 % in 2027Q1, about 0.7 % from mid-2027, then 0.65–0.75 %; always within the SNB range 0–2 %.</p>
<ul>
<li>Oil: +17.8 % y/y in 2026Q4, from recent Brent and USD increases still passing through; with drivers held constant this disappears after a year (the fall of headline in 2027), then about 1.6 % (the trend).</li>
<li>Rents: 1.7–1.8 % then 1.6 %; the reference rate stays at 1.25 %.</li>
<li>Imported excl. oil: around 0 %; dummies off, driver growth close to zero in CHF.</li>
<li>Domestic excl. rents (59 % weight): 0.4 % rising to 0.75 %, then about 0.6 %, driven by euro-area inflation (3.3 % passes through, then the 2.2 % average). It sets the long-run level.</li>
</ul>""")

Q(S, "scripts/06_forecasting.qmd", "evaluation <- read_data(", "q95   = point_h + 1.645 * sd_h)", 0,
  "The density forecast",
  r"""<p>How is the density built? Why use the out-of-sample errors from 05 rather than the model residuals? Where do 1 and 1.645 come from?</p>""",
  r"""<p>\(\pi_{T+h} \sim N(\hat\pi_{T+h|T},\, \hat\sigma_h^2)\) with \(\hat\sigma_h^2 = \frac1P\sum(e_{t+h|t} - \bar e_h)^2\) (course 2.5.2 II, out-of-sample density). The errors are those we really made in 2012–2026, so they include every source of uncertainty: future shocks, estimated parameters, re-estimated seasonal adjustment, driver paths and model misspecification. The residual variance would only cover the shocks and would be far too narrow at long horizons (and we have four blocks plus aggregation).</p>
<p>For a normal: 68 % of the mass lies within ±1 sd, 90 % within ±1.645 sd (5 % and 95 % quantiles). The median equals the point forecast (symmetric density).</p>""")

Q(S, "scripts/06_forecasting.qmd", "density$prob_0_2", "density$prob_negative", 0,
  "Probabilities from the density",
  r"""<p>How are these probabilities computed and what are the results?</p>""",
  r"""<p><code>pnorm(x, mean, sd)</code> is the normal distribution function (CDF): \(P(0 \le \pi \le 2) = \Phi\big(\frac{2-\hat\pi}{\sigma}\big) - \Phi\big(\frac{0-\hat\pi}{\sigma}\big)\), \(P(\pi &lt; 0) = \Phi\big(\frac{-\hat\pi}{\sigma}\big)\). The probability of staying in 0–2 % falls from about 100 % in 2026Q4 to about 60 % from 2028; the probability of negative inflation is about 25–28 % from mid-2027. These bands are wide because 2012–2026 includes large shocks.</p>""")

Q(S, "scripts/06_forecasting.qmd", "shock <- ifelse(fc_dates >= oil_shock_date", "shock_pi    <- aggregate_headline", 0,
  "Oil price scenario",
  r"""<p>Why <code>log100(1 + oil_shock_size / 100)</code>? Why is the effect on headline inflation temporary although the shock is permanent? How large is it?</p>""",
  r"""<p>Brent is in 100 × log, so a 50 % rise adds \(100\log(1.5) \approx 40.5\) to the log level from 2027Q1 on. Only the oil block is re-forecast (ECM with the new path; seasonal part added back) and the headline is re-aggregated with the other blocks unchanged.</p>
<p>The price level of oil products stays permanently higher, but y-y inflation compares with the level four quarters earlier: once that comparison level also includes the shock (from 2028Q1), inflation returns to the baseline. Effect: up to about +0.4 pp in 2027; small because oil products weigh only 2 %.</p>""")

Q(S, "scripts/06_forecasting.qmd", "history <- q[q$date >= as.Date(\"2018-01-01\")", "fan <- rbind(start, forecast_headline)", 0,
  "Fan chart",
  r"""<p>Why is a row with the last observation added to <code>fan</code>?</p>""",
  r"""<p>The bands and the point forecast start at 2026Q4, while the history ends at 2026Q3. Adding the last observed inflation as a row where all quantiles equal the observed value makes the forecast lines and bands start from the last observation, so the chart has no gap and the fan opens from a single point. The grey area is the SNB range 0–2 %, the dashed orange line the oil scenario.</p>""")


# ---------------------------------------------------------------------------
S = "16. Big picture"

Q(S, None, "", "", 0,
  "The whole project in one minute",
  r"""<p>Explain our forecasting approach from raw data to the fan chart in one minute.</p>""",
  r"""<p>We download Swiss CPI data and drivers from official sources (BFS, SNB, SECO, EIA, Eurostat, BWO), build quarterly series and two blocks the BFS does not publish (imported excl. oil, domestic excl. rents). Each of the four blocks is seasonally adjusted with X-13 and modelled separately: an ECM with Brent and CHF/USD for oil, ARIMA with drift, an economic driver and outlier dummies for the other three, chosen by BIC with clean residuals. Forecasts are made with our own recursion, the seasonal component is added back and the blocks are aggregated with the CPI weights, chain-linked as the BFS does. We evaluate the whole procedure out of sample from 55 origins (unbiasedness, efficiency, DM against four benchmarks), and use the variance of those errors for the density forecast and fan chart, plus a Brent scenario.</p>""")

Q(S, None, "", "", 0,
  "Why bottom-up?",
  r"""<p>Why forecast four blocks instead of headline CPI directly? What is the risk?</p>""",
  r"""<p>The blocks behave very differently (oil very volatile and driven by Brent, rents tied to the mortgage rate, goods to euro-area prices), so each can have its own model and driver; the forecast is interpretable (which block drives inflation) and allows conditional scenarios (oil). Risks: more parameters and estimation error, errors of the blocks can add up, and the aggregation must be exact (checked in 04). In our evaluation the bottom-up model beats all benchmarks, but only significantly against the naive ones and at \(h = 1\).</p>""")

Q(S, None, "", "", 0,
  "What is an optimal forecast?",
  r"""<p>What does "optimal forecast" mean in the course, and which properties of the errors follow?</p>""",
  r"""<p>Under squared-error loss, the optimal forecast is the conditional expectation \(E(\pi_{t+h}\mid\Omega_t)\). Its errors: mean zero (unbiased), uncorrelated with anything in \(\Omega_t\) (efficient: strong for the whole set, weak for past errors), at most MA(\(h-1\)) for \(h\)-step errors, and variance non-decreasing in \(h\). These are exactly the properties we test in 05 (absolute standards).</p>""")

Q(S, None, "", "", 0,
  "Conditional forecast assumptions",
  r"""<p>Our forecast is conditional on assumptions about the drivers. List them and say which matter most.</p>""",
  r"""<p>Brent and CHF/USD held at their last value (random walk), mortgage reference rate held at 1.25 %, euro-area HICP and goods prices in CHF growing at their average since 2000, CPI weights of 2026 held fixed, dummies zero (no new strong-franc period). The euro-area inflation assumption matters most for the long-run level because domestic goods weigh 59 %; oil matters for 2027 (scenario shows up to +0.4 pp for +50 % Brent).</p>""")

Q(S, None, "", "", 0,
  "Limitations and improvements",
  r"""<p>The professor asks: "What are the main weaknesses of your model and what would you do with more time?"</p>""",
  r"""<ul>
<li>Large shocks are not anticipated (2015, COVID, 2022); the efficiency tests are rejected at some horizons.</li>
<li>Gains over direct headline models are mostly not significant (about 50 forecasts).</li>
<li>Model choice was made on the full sample, so the evaluation is slightly favourable to us; the data are today's vintage, not real-time.</li>
<li>Driver paths are simple assumptions (random walk, historical mean); forecasting the drivers (e.g. a VAR or futures for Brent, SNB/ECB projections) could help.</li>
<li>The density is normal and symmetric with a variance estimated from a turbulent period; a skewed or simulated density, or time-varying variance, could be tried.</li>
<li>Weights before 2016 had to be recovered; the built blocks assume all oil imported and all rents domestic.</li>
</ul>""")

Q(S, None, "", "", 0,
  "In-sample vs out-of-sample",
  r"""<p>Which parts of the project are in-sample and which out-of-sample, and why do we need both?</p>""",
  r"""<p>In-sample (03, 04): model selection by BIC, coefficient estimates and residual checks, all on 2000Q1–2026Q3. They tell us the models are well specified, but a good fit does not guarantee good forecasts (overfitting). Out-of-sample (05): the whole procedure re-estimated at each origin with past data only, evaluated on outcomes it did not see. This measures real forecasting performance, and its errors give the density in 06.</p>""")

Q(S, None, "", "", 0,
  "Why start in 2000?",
  r"""<p>Why does the estimation sample start in 2000Q1 and not earlier, when the CPI is available from 1982?</p>""",
  r"""<ul>
<li>Different regime: inflation in 1988–1993 was four to five times higher in every block (03, section 2). The SNB introduced its current framework (price stability defined as 0–2 %) in December 1999, so 2000 is the start of the regime we forecast in.</li>
<li>Drivers: the euro-area HICP starts in 1996 and euro-area goods prices in 1999Q4; the euro itself exists from 1999. Our imported and domestic models need them.</li>
<li>Seasonality: the BFS records sale prices only since 2000, which changed the seasonal pattern of imported goods.</li>
<li>Cost: 106 quarters instead of about 170. Enough for models with 5–8 parameters, and a longer sample with a different mean would bias the drift.</li>
</ul>""")

Q(S, None, "", "", 0,
  "Why BIC rather than AIC?",
  r"""<p>We select the orders and the driver form by BIC. Why not AIC? What would change?</p>""",
  r"""<p>\(AIC = -2\ell + 2k\), \(BIC = -2\ell + k\ln n\). With \(n = 106\), \(\ln n = 4.66 > 2\): BIC penalises each extra parameter more and picks smaller models.</p>
<ul>
<li>BIC is consistent: if the true model is among the candidates, it is selected with probability 1 as \(n\to\infty\). AIC tends to overfit (selects too many lags even in large samples).</li>
<li>For forecasting, small models are usually better out of sample: every estimated parameter adds estimation error to the forecast (course: parsimony).</li>
<li>BIC alone is not enough: we keep only models whose residuals pass Ljung-Box (8 lags), so a too-small model with autocorrelated residuals is excluded.</li>
<li>With AIC we would probably get longer AR orders; the out-of-sample evaluation (05) is the real test of the choice.</li>
</ul>""")

Q(S, None, "", "", 0,
  "Why X-13 + ARIMA, not SARIMA?",
  r"""<p>Why do we adjust with X-13 and then fit non-seasonal ARIMAs, instead of fitting a SARIMA directly on the unadjusted series?</p>""",
  r"""<ul>
<li>The seasonal pattern of imported goods changes over time (03, section 3.1: Q4 from +1.84 to +0.23). X-13 lets the seasonal component evolve and also detects outliers (the level shifts we model with dummies).</li>
<li>Simpler block models: after adjustment we only choose \(p\) and \(q\) (12 candidates per driver form), and the dummies and drivers enter as plain regressors. A SARIMA \((p,1,q)(P,D,Q)_4\) adds seasonal orders to select and more parameters to estimate.</li>
<li>X-13 is the method used by statistical offices, and it forecasts the seasonal component, which we add back because the target (y-y headline) is not adjusted. For y-y inflation the seasonal part largely cancels anyway.</li>
<li>Rents and oil are hardly seasonal, so one approach for all four blocks is convenient: X-13 simply returns no seasonal component for rents.</li>
<li>Cost: two steps, so the uncertainty of the adjustment is not in the ARIMA standard errors. That is why X-13 is re-run at every origin in 05: the out-of-sample errors include it. A SARIMA with seasonal differencing would also allow a changing pattern; it is a valid alternative we did not test.</li>
</ul>""")


# ---------------------------------------------------------------------------
S = "17. Changing the code"

Q(S, "scripts/06_forecasting.qmd", "evaluation <- read_data(", "sd_h <-", 0,
  "Forecast 8 quarters instead of 12",
  r"""<p>The Board asks for a two-year forecast (8 quarters). What do you change, what runs differently, and what must be re-run in which order?</p>""",
  r"""<p>One line in <code>R/setup.R</code>: <code>fcst_horizon &lt;- 8</code>. Every script reads it (<code>H &lt;- fcst_horizon</code> in 05 and 06, <code>fit_blocks(q, fcst_horizon, ...)</code> in 04), so nothing else changes by hand:</p>
<ul>
<li><code>forecast_point()</code> builds 8 dates after the last observation (<code>seq(max(hist$date), by = "quarter", length.out = H + 1)[-1]</code>) and X-13 forecasts 8 seasonal factors.</li>
<li>05 evaluates h = 1..8 only: the error tables have 8 rows per test.</li>
<li>06 reads <code>var_error</code> from <code>output/eval_absolute.csv</code>, one row per horizon. So <b>05 must be re-run before 06</b>, otherwise <code>sd_h</code> has 12 values and 8 point forecasts. <code>main.R</code> already runs 05 before 06.</li>
</ul>
<p>The point forecasts for h = 1..8 are identical to before: the horizon does not change the estimation, only how far the loops iterate.</p>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "for (b in names(arima_vars)) {", "block_dummies[[b]] <- c(", 4,
  "Add an outlier dummy",
  r"""<p>You want to test an impulse dummy for rents in 2008Q4. Where do you add it, what happens automatically in 03, 04, 05 and 06, and how do you decide whether to keep it?</p>""",
  r"""<p>In <code>R/setup.R</code>, inside <code>arima_specs$rent$dummies</code>:</p>
<pre>outlier_2008q4 = c(from = "2008-10-01", to = "2008-10-01")</pre>
<p>(unique name, from = to for one quarter; a period dummy has from &lt; to).</p>
<ul>
<li>03: this loop reads <code>arima_specs</code>, builds the cumulated dummy and adds it to every candidate model, so the BIC grid is re-run with it. Being a one-quarter dummy, it is left out of the "no outlier" version.</li>
<li>04, 05, 06: <code>fit_arima()</code> builds it from the dates; it is zero in the forecast (<code>arima_newxreg()</code> holds its cumsum constant), and left out at early origins where 2008Q4 is not yet in the sample.</li>
</ul>
<p>Keep it if X-13 detects an outlier there, the coefficient is significant, BIC falls and the residual checks in 04 (Jarque-Bera, Ljung-Box) improve. A dummy only removes the quarter's influence on the estimates; it does not change the forecast directly.</p>""")

Q(S, "R/functions_data.R", "drivers <- drivers[order(drivers$date), ]", "for (k in 1:4) drivers", 1,
  "Change the form of a driver",
  r"""<p>How would you enter the mortgage rate with 4 lags instead of 2? With its change over 4 quarters? Could you use 6 lags? And how would you remove the driver entirely?</p>""",
  r"""<ul>
<li>4 lags: <code>driver_lags = 4</code> in <code>arima_specs$rent</code> (4 coefficients).</li>
<li>Change over 4 quarters: replace <code>driver_lags = 2</code> by <code>driver_sum = 4</code> (one coefficient on \(m_{t-1} - m_{t-5}\)); <code>fit_arima()</code> sums the lagged levels when <code>driver_sum</code> is set.</li>
<li>6 lags: not without changing this loop. <code>load_quarterly()</code> builds the lagged levels <code>_l1</code> to <code>_l4</code> only, so <code>k in 1:6</code> would be needed (and for euro-area goods prices, which start in 1999Q4, longer lags lose observations at the start of the sample).</li>
<li>No driver: delete <code>driver</code>, <code>driver_lags</code> (and <code>driver_path</code>). <code>fit_arima()</code> checks <code>is.null(spec$driver)</code>, and <code>arima_newxreg()</code> and <code>arima_forecast()</code> check <code>is.null(fit$driver_levels)</code>, so the block becomes a univariate ARIMA with drift and dummies.</li>
</ul>
<p>Any change should first go through the selection in 03: add the form to <code>driver_forms</code> and compare BIC.</p>""")

Q(S, "scripts/03_descriptive_analysis.qmd", 'block_driver <- c(rent = "mortgage_rate"', "dom_xrent = c(", 0,
  "Use a new driver",
  r"""<p>You want to try the SNB policy rate as driver of rents instead of the mortgage rate. List every step, file by file.</p>""",
  r"""<ol>
<li>02: add the quarterly policy rate (already cleaned in <code>policy_rate_clean.csv</code>, converted with <code>to_quarterly()</code>) as a column of <code>drivers</code> with one more <code>merge(..., all = TRUE)</code>, e.g. <code>policy_rate</code>.</li>
<li><code>R/functions_data.R</code>, <code>load_quarterly()</code>: add <code>"policy_rate"</code> to the loop that builds the lagged levels <code>_l1</code>..<code>_l4</code>.</li>
<li>03: set <code>block_driver["rent"] = "policy_rate"</code> (this line) and choose the candidate forms in <code>driver_forms$rent</code>; re-run the BIC grid and compare with the mortgage-rate grid.</li>
<li>If it wins: <code>driver = "policy_rate"</code> and the selected form in <code>arima_specs$rent</code> (<code>R/setup.R</code>). <code>driver_path</code> stays "level" (a rate, no trend).</li>
<li>Re-run 04 (coefficients, residuals), 05 (out-of-sample) and 06.</li>
</ol>
<p>Economically the mortgage reference rate is the better candidate: rents are legally indexed to it (VMWG Art. 13), and the policy rate passes to rents only through mortgage rates.</p>""")

Q(S, "R/setup.R", "dom_xrent = list(order   = c(1, 1, 0)", 'driver  = "hicp_ea"', 0,
  "Change an ARIMA order",
  r"""<p>A team member wants ARIMA(2,1,1) for domestic goods excl. rents. What do you change, does the forecast code still work with an MA term, and what do you check afterwards?</p>""",
  r"""<p>Change <code>order = c(2, 1, 1)</code>. Nothing else: <code>fit_arima()</code> passes the order to <code>arima()</code>, and <code>arima_forecast()</code> handles any p and q (the two inner loops run over <code>seq_len(p)</code> and <code>seq_len(q)</code>) (the MA part uses the observed residuals \(\varepsilon_T, \varepsilon_{T-1}, \ldots\) for the first q steps, then zero future shocks).</p>
<p>Checks:</p>
<ul>
<li>03: is it among the best by BIC, and do its residuals pass Ljung-Box (8 lags)? The selected (1,1,0) had the lowest BIC, so (2,1,1) adds two parameters for little gain in fit.</li>
<li>04: AR and MA roots (no near-cancellation, which makes the MA coefficient unstable), residual checks with <code>fitdf = 3</code>, and that <code>arima_forecast()</code> still equals <code>predict()</code>.</li>
<li>05: does it improve the out-of-sample MSFE? That is the real test.</li>
</ul>""")

Q(S, "scripts/03_descriptive_analysis.qmd", "for (name in names(arima_specs[[b]]$dummies)) {", "sample_2000[[name]] <- cumsum(D)", 0,
  "Start the estimation in 2005",
  r"""<p>What happens if you set <code>start_estimation &lt;- as.Date("2005-01-01")</code>? Which parts adapt, and what would break or be wrong?</p>""",
  r"""<p>Adapts: <code>load_quarterly(start_estimation)</code> cuts the sample in 04–06; <code>fit_arima()</code> drops a dummy whose period is not in the sample (<code>if (sum(D) &gt; 0)</code>), so the 2000Q4 rent dummy disappears without error. The X-13 and the oil trend start at the first date of the sample.</p>
<p>Breaks or wrong:</p>
<ul>
<li>03: this loop builds the cumulated dummies itself, without that check. The 2000Q4 dummy becomes a column of zeros, <code>arima()</code> fails for every candidate, <code>try()</code> skips them all and the rent grid is empty (we tested it): no rent model is selected. Remove the dummy from <code>arima_specs</code> first.</li>
<li>03: the descriptive statistics and seasonality tests are written for 2000 (<code>year_of(date) &gt;= 2000</code>, halves 2000–2012 and 2013–2026), so they would no longer describe the estimation sample.</li>
</ul>
<p>Also: 2005–2012Q3 leaves only 31 quarters for the first origin of 05.</p>""")

Q(S, "scripts/05_evaluation.qmd", "origins <- which(", "origins <- which(", 0,
  "Change the evaluation sample",
  r"""<p>What changes if <code>first_origin</code> is 2016Q4 instead of 2012Q4? And how would you evaluate excluding the 2021–2023 inflation surge?</p>""",
  r"""<ul>
<li>Origins 2016Q4..2026Q2: 39 instead of 55. Each first estimation uses 68 quarters; 05 runs faster.</li>
<li>Fewer errors per horizon (at h = 12 only 28 instead of 44), so less power in all tests and a noisier variance for the density in 06, which reads it from <code>eval_absolute.csv</code>.</li>
<li>The share of the 2021–2023 surge in the sample rises, so MSFE and error variances would rise too.</li>
</ul>
<p>Excluding the surge: keep the origins but filter the <b>targets</b> in <code>evaluated</code>, e.g. <code>evaluated &lt;- evaluated[!(evaluated$target &gt;= as.Date("2021-07-01") &amp; evaluated$target &lt;= as.Date("2023-10-01")), ]</code>, before the tests. The models are still estimated with those data at later origins; only the scored errors change. Report it as a robustness check, not the main result.</p>""")

Q(S, "scripts/06_forecasting.qmd", "shock <- ifelse(fc_dates >= oil_shock_date", "shock_pi    <-", 0,
  "A different oil scenario",
  r"""<p>(a) Brent falls 30 % from 2027Q3. (b) Brent rises 50 % in 2027 only, then returns to its baseline. What do you change?</p>""",
  r"""<p>(a) Settings only, in <code>R/setup.R</code>: <code>oil_shock_size &lt;- -30</code>, <code>oil_shock_date &lt;- as.Date("2027-07-01")</code>. The shift in log points is <code>log100(1 - 0.30)</code> = −35.7, added from 2027Q3 to the random-walk path of Brent.</p>
<p>(b) Needs a code change in the line <code>shock &lt;- ...</code>: the shock must also end, e.g.</p>
<pre>ifelse(fc_dates &gt;= oil_shock_date &amp; fc_dates &lt; as.Date("2028-01-01"),
       log100(1 + oil_shock_size / 100), 0)</pre>
<p>Then the ECM is fed a Brent path that goes up and back down. Y-y headline inflation rises during 2027 and falls below the baseline in 2028 (base effect: oil prices fall back relative to a year earlier).</p>
<p>Only the oil block changes; USD/CHF and the other blocks stay at the baseline. Second-round effects on domestic prices are not modelled.</p>""")

Q(S, "scripts/06_forecasting.qmd", "density <- data.frame(date  = fc_dates,", "density$prob_negative", 0,
  "Other bands and probabilities",
  r"""<p>How do you show 50 % and 95 % bands instead of 68 % and 90 %? How do you compute the probability that inflation is above 2 %?</p>""",
  r"""<p>A central band with coverage \(c\) is \(\text{point} \pm z\,\text{sd}\) with \(z = \Phi^{-1}\big((1+c)/2\big)\):</p>
<ul>
<li>50 %: <code>qnorm(0.75)</code> = 0.674; 95 %: <code>qnorm(0.975)</code> = 1.96 (90 %: <code>qnorm(0.95)</code> = 1.645).</li>
<li>Replace <code>1</code> and <code>1.645</code> in these columns by <code>qnorm(0.75)</code> and <code>qnorm(0.975)</code> (writing <code>qnorm()</code> is clearer than the number), and rename the columns and fan-chart labels.</li>
</ul>
<p>Probability above 2 %: <code>1 - pnorm(2, density$point, density$sd)</code>. Probability within 0–2 % is already there (<code>pnorm(2, ...) - pnorm(0, ...)</code>); the three probabilities below 0, within 0–2 and above 2 sum to one.</p>""")

Q(S, "R/functions_forecast.R", "ecm_forecast <- function", 'b[["d_oil_l1"]] * doil_prev', 0,
  "ECM with two lags",
  r"""<p>03 tests ECMs with 0–4 lags and we keep one. If you wanted two lags of the differences, which functions must change?</p>""",
  r"""<p>Two functions, because the lag structure is written out explicitly:</p>
<ul>
<li><code>fit_ecm()</code> (<code>R/functions_models.R</code>): add <code>d_oil_l2 = lag_k(d_oil, 2)</code>, <code>d_brent_l2</code>, <code>d_usd_l2</code> to <code>sr_data</code> and the three terms to the <code>lm()</code> formula.</li>
<li><code>ecm_forecast()</code> (here): add the three coefficients to the <code>doil</code> equation and keep the values two quarters back: initialise <code>doil_prev2</code> etc. with the observed changes at \(T-1\), and in the "move one quarter forward" step set <code>doil_prev2 &lt;- doil_prev</code> before updating <code>doil_prev</code>.</li>
</ul>
<p>Then 04 should confirm the residual checks, and 05 re-runs the evaluation. 03 uses <code>ecm_formula(L)</code> only for the comparison of lags; it is not used by the forecast.</p>""")

Q(S, "scripts/05_evaluation.qmd", "arima_fc <- arima_forecast(fit_arima(adj$sa, arima_specs$headline)", "ar1   = yoy_forecast(", 0,
  "Add a benchmark",
  r"""<p>How would you add an ARIMA(2,1,0) on headline CPI as a fifth benchmark in the evaluation?</p>""",
  r"""<ol>
<li><code>R/setup.R</code>: <code>headline_ar2 = list(order = c(2, 1, 0))</code> in <code>arima_specs</code>.</li>
<li>05, recursive loop: one more line like these two, <code>ar2_fc &lt;- arima_forecast(fit_arima(adj$sa, arima_specs$headline_ar2), adj$sa, H) + adj$sf_fc</code>, and a column <code>ar2 = yoy_forecast(hist$y_cpi, ar2_fc)</code> in <code>rows</code>.</li>
<li>05, relative standards: add <code>"ar2"</code> to <code>benchmarks &lt;- c("ar1", "arima", "mean", "rw")</code>. MSFE/MAFE ratios and DM tests follow.</li>
</ol>
<p>It uses the same X-13 adjustment of headline CPI as the other two benchmarks, re-run at each origin. The recursive loop gets slightly slower (one more ARIMA per origin).</p>""")

Q(S, "R/setup.R", "refresh_raw <- FALSE", "refresh_raw <- FALSE", 0,
  "Update with new data",
  r"""<p>The BFS publishes the CPI for 2026Q4. How do you update the whole forecast, and what changes automatically?</p>""",
  r"""<ol>
<li><code>refresh_raw &lt;- TRUE</code> here and <code>run_cleaning &lt;- TRUE</code> in <code>main.R</code>; 01 downloads every series again and records it in <code>download_log.csv</code>.</li>
<li>The BWO reference rate is not downloaded: if it changed, add the new row at the top of <code>bwo_reference_rate.xlsx</code> by hand.</li>
<li><code>source("main.R")</code>: 02 rebuilds <code>data/processed/</code>, 03–06 run again.</li>
</ol>
<p>Automatic: the last observation becomes 2026Q4, so <code>forecast_point()</code> forecasts 2027Q1–2029Q4; 05 gets one more origin; <code>latest_weights()</code> takes the weights of the last year in the data (new weights in 2027).</p>
<p>Not automatic: the model choices in <code>arima_specs</code> stay fixed. Check that 03 still selects the same models and that the dummies still make sense; and the texts and numbers in the notebooks and reports must be updated.</p>""")

Q(S, "scripts/04_model_estimation.qmd", "ljung_box_p   = ljung_box(e, 8, fitdf = k)", "arch_p        = ljung_box(e^2, 4)", 0,
  "Change a test setting",
  r"""<p>A reviewer asks for Ljung-Box with 12 lags in the residual checks. What do you change, and why does <code>fitdf</code> stay <code>k</code>?</p>""",
  r"""<p>Replace <code>8</code> by <code>12</code> in this line (and in the oil block, section 3 of 04; and in <code>select_arima()</code> if the selection should use the same test). The statistic then sums 12 squared autocorrelations and is compared with \(\chi^2(12 - k)\).</p>
<p><code>fitdf = k</code> is the number of ARMA coefficients (p + q) estimated on these residuals: each one uses up a degree of freedom, independent of the number of lags. The drift, dummies and driver coefficients are not counted, because they are regression terms, not ARMA dynamics. For the ARCH test on squared residuals no correction is made.</p>
<p>More lags give more power against seasonal or long autocorrelation but less against short-lag correlation; 8 lags = two years was chosen as a compromise for quarterly data.</p>""")


# ---------------------------------------------------------------------------
S = "18. Charts (ggplot)"

Q(S, "scripts/05_evaluation.qmd", "spaghetti <- ggplot() +", "theme_minimal(base_size = 11)", 0,
  "How a ggplot is built",
  r"""<p>Explain the logic of <code>ggplot()</code> with this chart: what are the layers, what does <code>aes()</code> do, and why is <code>ggplot()</code> called with no data here?</p>""",
  r"""<p>A ggplot is built in layers joined with <code>+</code>; each layer is drawn on top of the previous one:</p>
<ol>
<li><code>geom_hline()</code>: dotted horizontal lines at 0 and 2 % (SNB range), drawn first so they are behind the data.</li>
<li><code>geom_line(data = paths, ...)</code>: the forecast paths, thin and transparent (<code>alpha = 0.35</code>) because there are 55 of them.</li>
<li><code>geom_line(data = outcome, ...)</code>: the outcome (observed inflation from one year before the first origin), thick black line on top.</li>
<li><code>facet_wrap(~ panel)</code>: one panel per value of <code>panel</code> (AR(1), bottom-up), same axes.</li>
<li><code>labs()</code>: title, subtitle, axis labels, caption; <code>theme_minimal()</code>: the look.</li>
</ol>
<p><code>aes()</code> maps columns of the data to visual properties (x, y, colour, group). Fixed values like <code>colour = "#2b6cb0"</code> are set outside <code>aes()</code>.</p>
<p><code>ggplot()</code> has no data because the two lines come from different data frames (<code>paths</code> and <code>outcome</code>); each <code>geom_line()</code> gets its own <code>data</code> argument.</p>""")

Q(S, "scripts/05_evaluation.qmd", 'start <- unique(recursive[, c("origin", "pi_origin")])', "value = start$pi_origin, panel = panel))", 1,
  "Preparing the spaghetti data",
  r"""<p>What are <code>start</code> and <code>paths</code>? Why is <code>group = origin</code> needed in the chart, and what would the chart look like without <code>start</code>?</p>""",
  r"""<p><code>paths</code> stacks the forecasts in long format: one row per origin, target date and panel, with the forecast in <code>value</code>. The loop runs over the two panels and takes the column <code>ar1</code> or <code>model</code> of <code>recursive</code>. ggplot needs long format: one column for x, one for y, one for the grouping.</p>
<p><code>start</code> = one row per origin (<code>unique()</code>), used to add one point at the origin itself with the inflation observed there (<code>pi_origin</code>, <code>target = origin</code>). Each line then starts on the black outcome line and the reader sees where the forecast departs from. Without it, each line would start at h = 1, detached from the outcome.</p>
<p><code>group = origin</code>: one line per forecast origin. Without it, ggplot would join all points of a panel into a single zig-zag line, in order of the target date.</p>""")

Q(S, "scripts/05_evaluation.qmd", "variance_chart <- ggplot(absolute, aes(h, var_error))", "bg = \"white\")", 0,
  "Error variance chart and ggsave()",
  r"""<p>What does this chart show and why is it in the evaluation? What do <code>scale_x_continuous(breaks = 1:H)</code> and the <code>ggsave()</code> arguments do?</p>""",
  r"""<p>One point per horizon: the variance of our out-of-sample errors (<code>var_error</code> in <code>absolute</code>). An optimal forecast has an error variance that does not decrease with h (each extra quarter adds one unknown shock); the chart checks this property. The same variances are the density variances in 06.</p>
<p><code>breaks = 1:H</code>: one tick per horizon (1 to 12) instead of ggplot's default ticks (2.5, 5, ...).</p>
<p><code>ggsave()</code> writes the chart to <code>figures/</code>: <code>width</code> and <code>height</code> in inches, <code>dpi = 300</code> (print quality for the report), <code>bg = "white"</code> (otherwise <code>theme_minimal()</code> gives a transparent background in the PNG). Writing the object name alone (<code>variance_chart</code>) displays it in the notebook.</p>""")

Q(S, "scripts/05_evaluation.qmd", "cumulative_loss <- NULL", "theme_minimal(base_size = 11)", 0,
  "Cumulative loss chart",
  r"""<p>Explain the data step and the chart. Why <code>d[order(d$target), ]</code> before <code>cumsum()</code>, and why <code>colour = factor(h)</code> rather than <code>colour = h</code>? How do you read the lines?</p>""",
  r"""<p>For h = 1, 4, 8: the loss differential of the DM test, \(d_t = e_{model}^2 - e_{AR1}^2\), cumulated over target dates, separately for each horizon (one pass of the loop per h). <code>cumsum()</code> adds values in their current order, so the rows must be sorted by date first.</p>
<p><code>factor(h)</code>: h is a number, so <code>colour = h</code> would give a continuous colour gradient and one line for all horizons. As a factor it is a category: one line and one distinct colour per horizon, with a discrete legend titled "h".</p>
<p>Reading: a rising line means our model makes larger squared errors than the AR(1) in that period, falling means it wins. The last value equals \(n \times (MSFE_{model} - MSFE_{AR1})\). It shows <i>when</i> the DM result is earned: at h = 4 and 8 mainly during the 2022–2024 surge.</p>""")

Q(S, "scripts/06_forecasting.qmd", "history <- q[q$date >= as.Date(\"2018-01-01\")", "fan <- rbind(start, forecast_headline)", 0,
  "Fan chart: the data",
  r"""<p>Why is a row with the last observation added to the forecast table before plotting? What is in each column of that row?</p>""",
  r"""<p>The forecast starts in 2026Q4 and the history ends in 2026Q3. Without an extra row, the blue line and the bands would start one quarter after the black line, with a visible gap.</p>
<p>The added row is dated at the last observation, 2026Q3, and every column (point, all quantiles, scenario) equals observed inflation <code>last$pi_cpi</code>: at the origin there is no uncertainty, so the bands have zero width there and open from that point. <code>rbind(start, forecast_headline)</code> puts that row first, so the lines are drawn in date order (the two tables must have the same columns).</p>""")

Q(S, "scripts/06_forecasting.qmd", "fan_chart <- ggplot(fan, aes(date)) +", "theme_minimal(base_size = 11)", 0,
  "Fan chart: the layers",
  r"""<p>Go through the layers. Why is the 90 % ribbon drawn before the 68 % ribbon? Why <code>annotate()</code> instead of <code>geom_rect()</code> for the SNB range? How would you add a 50 % band?</p>""",
  r"""<ul>
<li><code>annotate("rect", ...)</code>: grey rectangle 0–2 % from 2018 to the end. <code>annotate()</code> draws one fixed shape; <code>geom_rect()</code> would draw one rectangle per row of <code>fan</code> (13 overlapping copies).</li>
<li>Two <code>geom_ribbon()</code>: the area between <code>ymin</code> and <code>ymax</code>. The wide 90 % band (q5–q95) first, light (<code>alpha = 0.18</code>); the 68 % band (q16–q84) on top, darker. Drawn in the other order, the 90 % ribbon would cover the 68 % one.</li>
<li>Blue line: point forecast; orange dashed: oil scenario; black: observed history (own <code>data = history</code>).</li>
<li>The subtitle is built with <code>paste0()</code> from <code>oil_shock_size</code> and <code>oil_shock_date</code>, so it stays correct when the scenario settings change.</li>
</ul>
<p>50 % band: compute <code>q25 = point - qnorm(0.75) * sd</code> and <code>q75</code> in the density table (and in the added origin row), then one more <code>geom_ribbon(aes(ymin = q25, ymax = q75), ...)</code> after the 68 % ribbon with a higher alpha.</p>""")
