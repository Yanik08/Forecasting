# =============================================================================
# evan/e_evaluation.R – Évaluation hors échantillon de NOTRE modèle
# Repris de Scripts/06_evaluation.qmd (code de l'équipe), adapté à mes modèles :
# dummies d'impulsion 2000Q4 (loyers), 2011Q4 (importé), 2023Q1 (domestique).
# On ne garde que ce dont on a besoin pour les 4 tests du cours
# (biais, Mincer-Zarnowitz, efficience forte, efficience faible).
# =============================================================================


# 0. Préparation ----

# Ouvre le package qui construit les chemins à partir de la racine du projet.
library(here)
install.packages("sandwich")
# Ouvre la boîte à outils pour manipuler des tableaux de données.
library(tidyverse)
# Ouvre le package des écarts-types de Newey-West (HAC), utilisés par wald_hac() de l'équipe.
library(sandwich)
# Charge toutes les fonctions de l'équipe (forecast_point, wald_hac, weak_efficiency_p, ...).
source(here("R", "models.R"))

# Charge les données trimestrielles dès 2000Q1 (log x 100, poids, inflation totale pi_cpi).
q <- load_quarterly(as.Date("2000-01-01"))
# Horizon de prévision : 12 trimestres.
H <- 12


# 1. Nos spécifications (les modèles corrigés de e_loyer.R) ----

# Loyers : ARIMA(3,1,0) + drift + dummy d'impulsion en 2000Q4 (début = fin = même trimestre).
# Importé : ARIMA(0,1,2) + drift + dummy franc fort 2009Q1-2016Q4 + dummy d'impulsion 2011Q4 (dummy2).
# Domestique : ARIMA(1,1,1) + drift + dummy d'impulsion en 2023Q1.
specs <- list(rent      = list(order = c(3, 1, 0), dummy = c(from = "2000-10-01", to = "2000-10-01")),
              imp_xoil  = list(order = c(0, 1, 2), dummy = c(from = "2009-01-01", to = "2016-10-01"),
                               dummy2 = c(from = "2011-10-01", to = "2011-10-01")),
              dom_xrent = list(order = c(1, 1, 1), dummy = c(from = "2023-01-01", to = "2023-01-01")))


# 2. fit_arima avec une 2e dummy (uniquement dans MA session, models.R n'est pas modifié) ----
# La fonction de l'équipe n'accepte qu'une dummy ; l'importé en a besoin de deux.
# On recopie fit_arima de R/models.R et on ajoute seulement la partie « dummy2 ».
# Comme cette version porte le même nom, forecast_point() de l'équipe l'utilisera automatiquement.
# Pourquoi la prévision reste juste : arima_paths() n'utilise la dummy que pour les valeurs
# passées de la partie AR ; l'importé est un MA(2) pur (aucun AR), donc dummy2 n'y joue aucun rôle.

fit_arima <- function(y, spec, dates = NULL) {
  # Régresseur de la tendance (drift) : 1, 2, 3, ..., n.
  xreg <- cbind(drift = seq_along(y))
  # Par défaut, pas de dummy enregistrée.
  dummy_growth <- NULL
  # Si une 1re dummy est demandée : 1 entre "from" et "to", 0 ailleurs.
  if (!is.null(spec$dummy)) {
    D <- as.numeric(dates >= as.Date(spec$dummy[["from"]]) & dates <= as.Date(spec$dummy[["to"]]))
    # On ne l'ajoute que si la période est dans l'échantillon (origines anciennes : pas encore arrivée).
    if (any(D == 1)) { xreg <- cbind(xreg, dummy = cumsum(D)); dummy_growth <- D }
  }
  # NOUVEAU : même chose pour une 2e dummy, ajoutée comme régresseur « dummy2 ».
  if (!is.null(spec$dummy2)) {
    D2 <- as.numeric(dates >= as.Date(spec$dummy2[["from"]]) & dates <= as.Date(spec$dummy2[["to"]]))
    # Ajoutée seulement si 2011Q4 est déjà dans l'échantillon de l'origine.
    if (any(D2 == 1)) xreg <- cbind(xreg, dummy2 = cumsum(D2))
  }
  # Arguments de l'estimation : ordre ARIMA, pas de partie saisonnière, régresseurs.
  args <- list(x = y, order = spec$order, seasonal = list(order = c(0, 0, 0), period = 4), xreg = xreg)
  # Estimation par maximum de vraisemblance ; si elle échoue (petit échantillon), on passe à CSS.
  fit <- tryCatch(do.call(stats::arima, args), error = function(e) do.call(stats::arima, c(args, method = "CSS")))
  # Garde la 1re dummy, comme la fonction de l'équipe (utilisée par arima_paths), puis renvoie le modèle.
  fit$dummy_growth <- dummy_growth
  fit
}


# 3. Les prévisions passées (boucle hors échantillon) ----

# Origines : de 2012Q4 jusqu'à l'avant-dernier trimestre (comme l'équipe), pour avoir au moins 1 valeur observée.
origins <- which(q$date >= as.Date("2012-10-01") & q$date < max(q$date))
# Vérifie : première et dernière origine, puis nombre d'origines (on attend 55).
range(q$date[origins])
length(origins)

# Pour chaque origine t : données jusqu'à t seulement, X-13 + estimation des 4 blocs + prévision sur 12 trimestres.
# (prend quelques minutes : X-13 tourne 4 fois par origine)
recursive <- map_dfr(origins, function(t) {
  # Les données disponibles à la date t, rien après.
  hist <- q[1:t, ]
  # Prévision complète de l'équipe (X-13, ECM pétrole, ARIMA avec NOS specs, agrégation).
  fc <- forecast_point(hist, H, specs)
  # Une ligne par horizon : origine, h, date visée, prévision, et l'info connue en t (pour l'efficience forte).
  tibble(origin = q$date[t], h = 1:H, target = fc$dates, model = fc$headline,
         pi_origin = hist$pi_cpi[t], brent_yy_origin = hist$y_brent[t] - hist$y_brent[t - 4])
})

# Ajoute la valeur observée (inflation totale sur un an à la date visée) ; NA si pas encore observée.
recursive <- left_join(recursive, select(q, target = date, actual = pi_cpi), by = "target")
# Garde les prévisions dont on connaît le résultat, et calcule l'erreur = observé - prévu.
evaluated <- recursive %>% filter(!is.na(actual)) %>% mutate(error = actual - model)
# Nombre de prévisions évaluées par horizon (on attend 55 à h = 1, 44 à h = 12).
count(evaluated, h)
# Enregistre toutes les prévisions passées dans mon dossier.
write_csv(recursive, here("evan", "eval_forecasts_evan.csv"))


# 4. Les 4 tests du cours, horizon par horizon ----
# Les erreurs à l'horizon h se chevauchent (MA(h-1)) : wald_hac() utilise des écarts-types de Newey-West.
#   Biais : erreur = tau ; H0 : tau = 0.
#   Mincer-Zarnowitz : observé = a + b x prévu ; H0 : a = 0 et b = 1 (ensemble).
#   Efficience forte : erreur = b0 + b1 x prévu + b2 x inflation en t + b3 x Brent sur un an en t ; H0 : tous = 0.
#   Efficience faible : les erreurs sont au plus MA(h-1) (Ljung-Box sur les résidus d'un MA(h-1)).
# p-value < 0,05 : la propriété est rejetée.

absolute <- evaluated %>%
  # On fait les tests séparément pour chaque horizon h.
  group_by(h) %>%
  group_modify(function(d, key) {
    # Régression de Mincer-Zarnowitz.
    mz <- lm(actual ~ model, data = d)
    # Régression du biais (l'erreur sur une constante seule).
    unbias <- lm(error ~ 1, data = d)
    # Régression de l'efficience forte (l'erreur sur l'info connue à l'origine).
    strong <- lm(error ~ model + pi_origin + brent_yy_origin, data = d)
    # Une ligne de résultats : nombre d'erreurs, erreur moyenne, RMSE, a et b de MZ, puis les 4 p-values.
    tibble(n = nrow(d), mean_error = mean(d$error), rmse = sqrt(mean(d$error^2)),
           mz_alpha = coef(mz)[[1]], mz_beta = coef(mz)[[2]],
           mz_p = wald_hac(mz, diag(2), c(0, 1), key$h),
           unbiased_p = wald_hac(unbias, matrix(1), 0, key$h),
           strong_eff_p = wald_hac(strong, diag(4), rep(0, 4), key$h),
           weak_eff_p = weak_efficiency_p(d$error, key$h))
  }) %>%
  ungroup()

# Affiche le tableau des tests, arrondi à 3 décimales.
mutate(absolute, across(-c(h, n), ~ round(.x, 3)))
# Enregistre le tableau dans mon dossier.
write_csv(absolute, here("evan", "eval_absolute_evan.csv"))
