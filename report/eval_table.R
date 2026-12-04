# eval_table.R -----------------------------------------------------------------
# Out-of-sample evaluation table (format of the course example): our model
# against one benchmark, by horizon. Test statistics with p-values in
# brackets. Reads the results of 06_evaluation.qmd (output/eval_absolute.csv
# and output/eval_relative.csv); nothing is re-estimated here.
# Writes report/eval_table.tex (compile with pdflatex).

library(here)
library(tidyverse)

# Benchmark: ar1, arima, rw or mean
benchmark <- "ar1"
bench_label <- c(ar1   = "AR(1) Benchmark",
                 arima = "Headline ARIMA(0,1,1)",
                 rw    = "Random Walk",
                 mean  = "Historical Mean")[[benchmark]]
bench_note  <- c(ar1   = "an AR(1) on quarterly headline inflation, i.e. ARIMA(1,1,0) with drift on seasonally adjusted headline CPI",
                 arima = "an ARIMA(0,1,1) with drift on seasonally adjusted headline CPI",
                 rw    = "a random walk on headline y-o-y inflation",
                 mean  = "the historical mean of headline y-o-y inflation")[[benchmark]]

# Results of 06: absolute standards (do not depend on the benchmark) and
# relative standards against the chosen benchmark
absolute <- read_csv(here("output", "eval_absolute.csv"), show_col_types = FALSE)
relative <- read_csv(here("output", "eval_relative.csv"), show_col_types = FALSE)
relative <- relative[relative$benchmark == benchmark, ]
table    <- left_join(relative, absolute, by = "h")

# Forecast origins and targets, for the notes
forecasts <- read_csv(here("output", "eval_forecasts.csv"), show_col_types = FALSE)
forecasts <- forecasts[!is.na(forecasts$actual), ]
yq <- function(d) paste0(year(d), "Q", quarter(d))

# One table row per horizon: "statistic (p-value)" in each test column
f2 <- function(x) formatC(x, format = "f", digits = 2)
sp <- function(stat, p) paste0(f2(stat), " (", f2(p), ")")
rows <- paste(table$h,
              f2(table$msfe_ratio), sp(table$dm_msfe_stat, table$dm_msfe_p),
              f2(table$mafe_ratio), sp(table$dm_mafe_stat, table$dm_mafe_p),
              sp(table$mz_stat, table$mz_p),
              sp(table$unbiased_t, table$unbiased_p),
              sp(table$strong_eff_stat, table$strong_eff_p),
              sp(table$weak_eff_stat, table$weak_eff_p),
              sep = " & ")
rows <- gsub("-", "$-$", rows, fixed = TRUE)    # proper minus signs in LaTeX

notes <- paste0(
  "\\textit{Notes:} This table reports pseudo-out-of-sample evaluation metrics for headline CPI ",
  "year-on-year inflation forecast by our bottom-up model (oil ECM and three ARIMA blocks with ",
  "external drivers, aggregated with the CPI weights) against ", bench_note, ". Recursive (expanding-window) ",
  "estimation from 2000Q1, forecast origins ", yq(min(forecasts$origin)), "--", yq(max(forecasts$origin)),
  ", targets up to ", yq(max(forecasts$target)), " (", table$n[1], " forecasts at H = 1, ",
  table$n[nrow(table)], " at H = ", nrow(table), "). ",
  "Columns 2 and 4: ratios of mean squared and mean absolute forecast errors, model over benchmark ",
  "(values $<$ 1.00 denote model outperformance). ",
  "DM: Diebold-Mariano statistic, Newey-West long-run variance with $H-1$ lags, standard normal (negative: model more accurate). ",
  "MZ: Mincer-Zarnowitz Wald statistic, $H_0$: $a = 0$, $b = 1$ in actual $= a + b\\,$forecast. ",
  "Unbias: $t$-statistic of the mean forecast error. ",
  "Strong Eff: Wald statistic, $H_0$: the forecast, current inflation, the y-o-y change in Brent and ",
  "the last known forecast error do not predict the error. ",
  "Weak Eff: Ljung-Box statistic on the residuals of an MA($H-1$) fitted to the errors. ",
  "Regression tests use Newey-West standard errors with $H-1$ lags. All $p$-values in parentheses.")

# LaTeX document: the notes take the width of the table (saved box)
tex <- c(
  "\\documentclass[10pt,a4paper,landscape]{article}",
  "\\usepackage[utf8]{inputenc}", "\\usepackage[T1]{fontenc}", "\\usepackage{lmodern}",
  "\\usepackage[margin=1.5cm]{geometry}", "\\usepackage{booktabs,caption}",
  "\\pagestyle{empty}", "\\newsavebox{\\tablebox}",
  "\\begin{document}",
  "\\begin{table}[h]\\centering",
  paste0("\\caption{Out-of-Sample Predictive Evaluation: Bottom-up Model vs.\\ ", bench_label, "}"),
  "\\sbox{\\tablebox}{\\large\\begin{tabular}{rcccccccc}", "\\toprule",
  "\\textbf{H} & \\textbf{MSFE} & \\textbf{DM MSFE} & \\textbf{MAFE} & \\textbf{DM MAFE} & \\textbf{MZ Test} & \\textbf{Unbias} & \\textbf{Strong Eff} & \\textbf{Weak Eff} \\\\",
  "\\midrule",
  paste0(rows, " \\\\"),
  "\\bottomrule", "\\end{tabular}}",
  "\\usebox{\\tablebox}\\\\[0.4em]",
  "\\parbox{\\wd\\tablebox}{\\footnotesize\\raggedright", notes, "}",
  "\\end{table}",
  "\\end{document}")
writeLines(tex, here("report", "eval_table.tex"))
message("report/eval_table.tex written")
