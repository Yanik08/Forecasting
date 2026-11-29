# BLOC 1 – Préparation
# Packages et fonctions de l'équipe (R/models.R, avec tes dummies), puis les mêmes paramètres que main.R :
# les données dès 2000Q1, l'horizon de 12 trimestres, les spécifications des 3 blocs ARIMA (copiées de main.R),
# et les origines de l'évaluation comme dans le 06 : de 2012Q4 à l'avant-dernier trimestre (on attend 55 origines).
library(here)
library(tidyverse)
source(here("R", "models.R"))
q <- load_quarterly(as.Date("2000-01-01"))
H <- 12
specs <- list(rent      = list(order = c(3, 1, 0), dummy = c(from = "2000-10-01", to = "2000-10-01")),
              imp_xoil  = list(order = c(0, 1, 2), dummy = c(from = "2009-01-01", to = "2016-10-01"),
                               dummies = list(ls_2011q4 = c(from = "2011-10-01", to = "2011-10-01"))),
              dom_xrent = list(order = c(1, 1, 1), dummy = c(from = "2023-01-01", to = "2023-01-01")))
origins <- which(q$date >= as.Date("2012-10-01") & q$date < max(q$date))
length(origins)

# BLOC 2 – Fonction qui choisit l'ordre ARIMA(p,1,q) par BIC
# Pour une série désaisonnalisée y, on estime les 12 modèles (p = 0..3, q = 0..2), avec drift et les dummies du bloc,
# grâce à fit_arima() de l'équipe. On garde le BIC de chacun et on renvoie l'ordre du BIC le plus bas.
# Si un modèle n'arrive pas à être estimé (cela arrive sur les petits échantillons du début), on lui donne BIC = Inf,
# pour qu'il ne soit jamais choisi.
choisir_ordre <- function(y, spec, dates) {
  grille <- expand_grid(p = 0:3, q = 0:2)
  grille$bic <- map2_dbl(grille$p, grille$q, function(p, q) {
    spec$order <- c(p, 1, q)
    fit <- tryCatch(suppressWarnings(fit_arima(y, spec, dates)), error = function(e) NULL)
    b <- if (is.null(fit)) NA else tryCatch(BIC(fit), error = function(e) NA)
    if (is.na(b)) Inf else b
  })
  meilleur <- grille[which.min(grille$bic), ]
  c(meilleur$p, 1, meilleur$q)
}

# BLOC 3 – Test sur tout l'échantillon (2000Q1-2026Q3)
# fit_blocks() fait la désaisonnalisation X-13 des 4 blocs (on n'utilise ici que les séries désaisonnalisées, "adj").
# Pour chaque bloc ARIMA, on applique choisir_ordre() et on compare à l'ordre utilisé par l'équipe (choisi dans le 03,
# mais SANS les dummies d'impulsion). Si un ordre change, c'est que tes dummies modifient aussi le meilleur modèle.
fits <- fit_blocks(q, H, specs)
choix <- map(names(specs), function(b) choisir_ordre(fits$adj[[b]]$sa, specs[[b]], q$date)) %>% set_names(names(specs))

# BLOC 4 – Les 3 meilleurs modèles par bloc : écart de BIC et Ljung-Box
# Pour chaque bloc ARIMA, on ré-estime les 12 modèles sur tout l'échantillon (avec les dummies) et on garde les 3 meilleurs BIC.
# ecart_bic = BIC - BIC du meilleur : moins de 2, quasi équivalent ; plus de 6, différence nette.
# lb_p = Ljung-Box sur 8 retards (H0 : pas d'autocorrélation) ; on veut lb_p > 0,05.
top3 <- map_dfr(names(specs), function(b) {
  map_dfr(transpose(expand_grid(p = 0:3, q = 0:2)), function(g) {
    s <- specs[[b]]; s$order <- c(g$p, 1, g$q)
    fit <- tryCatch(suppressWarnings(fit_arima(fits$adj[[b]]$sa, s, q$date)), error = function(e) NULL)
    if (is.null(fit)) return(NULL)
    tibble(bloc = b, ordre = paste(s$order, collapse = ","), bic = BIC(fit),
           lb_p = Box.test(residuals(fit), lag = 8, type = "Ljung-Box", fitdf = g$p + g$q)$p.value)
  })
})

# BLOC 5 – fit_blocks() avec choix automatique des ordres
# Copie de fit_blocks() de l'équipe (R/models.R) : X-13 sur les 4 blocs, ECM pour le pétrole, ARIMA pour les 3 autres.
# Une seule différence : avant d'estimer chaque ARIMA, on remplace l'ordre fixe par celui que choisit le BIC
# sur les données disponibles (choisir_ordre, bloc 2). Les dummies restent celles de "specs".
fit_blocks_bic <- function(hist, H, specs) {
  adj <- lapply(setNames(nm = block_names), function(b) x13_adjust(hist[[paste0("cpi_", b)]], min(hist$date), H))
  ecm <- fit_ecm(adj$oil$sa, hist$y_brent, hist$y_usd)
  arima <- lapply(setNames(nm = names(specs)), function(b) {
    s <- specs[[b]]
    s$order <- choisir_ordre(adj[[b]]$sa, s, hist$date)
    fit_arima(adj[[b]]$sa, s, hist$date)
  })
  list(adj = adj, ecm = ecm, arima = arima)
}

# BLOC 6 – La boucle sur les 55 origines (expanding window, comme dans le 06)
# À chaque origine t : données 2000Q1..t seulement -> X-13 + choix des ordres par BIC + estimation -> prévision h = 1..12
# (forecast_point() de l'équipe, à qui on passe nos modèles). On garde aussi l'ordre choisi pour chaque bloc (p,d,q).
# message() affiche la date de l'origine en cours, pour suivre l'avancement. Compter environ 5 à 10 minutes.
# À la fin, on ajoute la valeur observée (actual) et on enregistre le tout dans evan/.
eval_bic <- map_dfr(origins, function(t) {
  message(q$date[t])
  hist   <- q[1:t, ]
  fits_t <- fit_blocks_bic(hist, H, specs)
  fc     <- forecast_point(hist, H, specs, fits = fits_t)
  tibble(origin = q$date[t], h = 1:H, target = fc$dates, model_bic = fc$headline,
         ordre_rent = paste(fits_t$arima$rent$arma[c(1, 6, 2)], collapse = ","),
         ordre_imp  = paste(fits_t$arima$imp_xoil$arma[c(1, 6, 2)], collapse = ","),
         ordre_dom  = paste(fits_t$arima$dom_xrent$arma[c(1, 6, 2)], collapse = ","))
}) %>% left_join(q %>% select(target = date, actual = pi_cpi), by = "target")
write_csv(eval_bic, here("evan", "eval_forecasts_bic.csv"))

# BLOC 7 – Qui se trompe le moins : ordres fixes (06 de l'équipe) ou ordres choisis par BIC à chaque origine ?
# On joint nos prévisions BIC aux prévisions à ordres fixes du 06 (output/eval_forecasts.csv, colonne "model"),
# pour les mêmes origines et horizons, et on garde les cas où le résultat est connu.
# Par horizon : MSFE (moyenne des erreurs au carré) de chaque version, ratio = MSFE BIC / MSFE fixe (< 1 : BIC meilleur),
# et p-value du test de Diebold-Mariano de l'équipe (dm_test) : H0 = même précision.
fixe <- read_csv(here("output", "eval_forecasts.csv"), show_col_types = FALSE) %>% select(origin, h, model)
comp <- eval_bic %>% left_join(fixe, by = c("origin", "h")) %>% filter(!is.na(actual)) %>%
  mutate(e_bic = actual - model_bic, e_fixe = actual - model)
comp %>% group_by(h) %>%
  summarise(n = n(), msfe_fixe = mean(e_fixe^2), msfe_bic = mean(e_bic^2), ratio = msfe_bic / msfe_fixe,
            dm_p = dm_test(e_bic, e_fixe, first(h))[["p"]]) %>%
  mutate(across(where(is.double), ~ round(.x, 3)))

# BLOC 8 – Le BIC change-t-il souvent d'avis ?
# Pour chaque bloc, on compte combien de fois (sur les 55 origines) chaque ordre a été choisi.
# Une seule ligne par origine suffit (h = 1), puisque l'ordre est le même pour les 12 horizons d'une origine.
eval_bic %>% filter(h == 1) %>% count(ordre_rent) %>% arrange(desc(n))
eval_bic %>% filter(h == 1) %>% count(ordre_imp)  %>% arrange(desc(n))
eval_bic %>% filter(h == 1) %>% count(ordre_dom)  %>% arrange(desc(n))
top3 %>% group_by(bloc) %>% mutate(ecart_bic = bic - min(bic)) %>% slice_min(bic, n = 3) %>% mutate(across(where(is.double), ~ round(.x, 3)))