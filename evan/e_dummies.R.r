# Ouvre le package qui construit les chemins à partir de la racine du projet.
library(here)
# Ouvre la boîte à outils pour manipuler des tableaux de données.
library(tidyverse)
# Charge en mémoire toutes les fonctions de l'équipe (fit_arima, fit_blocks, etc.).
source(here("R", "models.R"))
# Charge les données dès 2000Q1 (log x 100, avec les poids) dans la boîte "q".
q <- load_quarterly(as.Date("2000-01-01"))

# BLOC 1 – Préparation
# On ouvre les packages ("here" pour les chemins, "tidyverse" pour les tableaux),
# on charge toutes les fonctions de l'équipe (fit_arima, fit_blocks, ...) depuis R/models.R,
# puis on charge les données trimestrielles dès 2000Q1 (log x 100, avec les poids) dans "q".
library(here)
library(tidyverse)
source(here("R", "models.R"))
q <- load_quarterly(as.Date("2000-01-01"))

# BLOC 2 – Les modèles de l'équipe, tels qu'ils sont aujourd'hui
# On recopie la liste des modèles de main.R (arima_specs, lignes 33-40), seulement pour les 3 blocs ARIMA.
# Chaque bloc a un ordre ARIMA(p,1,q) ; seul l'importé a une dummy : la période franc fort 2009Q1-2016Q4.
# fit_blocks() désaisonnalise avec X-13 puis estime les 3 ARIMA et l'ECM : c'est notre point de départ.
specs_equipe <- list(rent      = list(order = c(3, 1, 0)),
                     imp_xoil  = list(order = c(0, 1, 2), dummy = c(from = "2009-01-01", to = "2016-10-01")),
                     dom_xrent = list(order = c(1, 1, 1)))
fits_equipe <- fit_blocks(q, 12, specs_equipe)
fits_equipe <- fit_blocks(q, 12, specs_equipe)

# BLOC 3 – Diagnostic des résidus sans nos dummies
# Deux tests sur les résidus de chaque bloc ARIMA :
#   - Jarque-Bera : H0 = résidus normaux. Une p-value < 0,05 veut dire que la normalité est rejetée.
#   - Ljung-Box sur 8 retards : H0 = pas d'autocorrélation. fitdf retire le nombre de coefficients ARMA.
# sapply() applique le même test aux 3 modèles d'un coup et renvoie une p-value par bloc.
library(tseries)
sapply(fits_equipe$arima, function(f) jarque.bera.test(residuals(f))$p.value)

# BLOC 4 – Ajout des dummies d'impulsion pour les loyers et le domestique
# On part des modèles de l'équipe et on ajoute une dummy à 2 blocs, avec l'écriture que fit_arima() accepte déjà :
# dummy = c(from, to). Avec from = to, la dummy vaut 1 sur un seul trimestre : c'est une dummy d'impulsion.
# 2000Q4 commence le 1er octobre 2000 (loyers), 2023Q1 le 1er janvier 2023 (domestique). L'importé ne change pas pour l'instant.
specs_dum <- specs_equipe
specs_dum$rent$dummy      <- c(from = "2000-10-01", to = "2000-10-01")
specs_dum$dom_xrent$dummy <- c(from = "2023-01-01", to = "2023-01-01")
fits_dum <- fit_blocks(q, 12, specs_dum)

# BLOC 5 – Est-ce que ça a corrigé le problème ?
# On refait les deux tests du bloc 3 sur les nouveaux modèles : on veut maintenant Jarque-Bera > 0,05 pour rent et dom_xrent,
# et Ljung-Box toujours > 0,05. La dernière ligne affiche le coefficient de chaque dummy et sa t-stat
# (coefficient / écart-type) : si |t| > 2, la dummy est significative.
sapply(fits_dum$arima, function(f) jarque.bera.test(residuals(f))$p.value)
sapply(fits_dum$arima, function(f) Box.test(residuals(f), lag = 8, type = "Ljung-Box", fitdf = sum(f$arma[1:4]))$p.value)
lapply(fits_dum$arima, function(f) round(coef(f) / sqrt(diag(f$var.coef)), 2))

# BLOC 6 – Nouvelle version de fit_arima() qui accepte plusieurs dummies
# Copie de fit_arima() de l'équipe (R/models.R, lignes 101-119), avec une seule différence :
# en plus de l'ancienne écriture spec$dummy = c(from, to), elle lit spec$dummies = list(nom = c(from, to), ...).
# Pour chaque période, on crée D (1 dans la période, 0 sinon), on l'ajoute cumulée aux régresseurs
# (= saut de croissance pendant la période), et on garde D dans "dummy_growth", une colonne par dummy.
# Une dummy dont la date n'est pas dans l'échantillon est ignorée (utile pour l'évaluation récursive).
fit_arima <- function(y, spec, dates = NULL) {
  seasonal_order <- if (is.null(spec$seasonal)) c(0, 0, 0) else spec$seasonal
  xreg <- cbind(drift = seq_along(y))
  dummy_growth <- NULL
  periods <- spec$dummies
  if (!is.null(spec$dummy)) periods <- c(list(dummy = spec$dummy), periods)
  for (name in names(periods)) {
    D <- as.numeric(dates >= as.Date(periods[[name]][["from"]]) &
                      dates <= as.Date(periods[[name]][["to"]]))
    if (any(D == 1)) {
      xreg <- cbind(xreg, cumsum(D))
      colnames(xreg)[ncol(xreg)] <- name
      dummy_growth <- cbind(dummy_growth, D)
      colnames(dummy_growth)[ncol(dummy_growth)] <- name
    }
  }
  args <- list(x = y, order = spec$order,
               seasonal = list(order = seasonal_order, period = 4), xreg = xreg)
  fit <- tryCatch(do.call(stats::arima, args),
                  error = function(e) do.call(stats::arima, c(args, method = "CSS")))
  fit$dummy_growth <- dummy_growth
  fit
}

# BLOC 7 – Deuxième dummy pour l'importé : impulsion 2011Q4
# On garde la dummy franc fort (spec$dummy) et on ajoute la nouvelle dans spec$dummies, nommée "ls_2011q4"
# (2011Q4 commence le 1er octobre 2011). On ré-estime tout, puis on refait les tests du bloc 5.
specs_dum$imp_xoil$dummies <- list(ls_2011q4 = c(from = "2011-10-01", to = "2011-10-01"))
fits_dum <- fit_blocks(q, 12, specs_dum)
sapply(fits_dum$arima, function(f) jarque.bera.test(residuals(f))$p.value)
sapply(fits_dum$arima, function(f) Box.test(residuals(f), lag = 8, type = "Ljung-Box", fitdf = sum(f$arma[1:4]))$p.value)
lapply(fits_dum$arima, function(f) round(coef(f) / sqrt(diag(f$var.coef)), 2))

# BLOC 8 – arima_newxreg() et arima_polys() avec plusieurs dummies
# arima_newxreg (R/models.R, l. 124-128) : prépare les régresseurs futurs pour predict(). Le drift continue (n+1, ..., n+h)
# et chaque dummy cumulée reste figée à sa dernière valeur (D = 0 dans le futur) : une colonne par dummy au lieu d'une seule.
# arima_polys (l. 151-159) : lit les coefficients du modèle. Seule la ligne "delta" change : un coefficient
# par dummy (dans l'ordre des colonnes de dummy_growth) au lieu du seul coefficient nommé "dummy".
arima_newxreg <- function(fit, n, h) {
  out <- cbind(drift = n + 1:h)
  D <- fit$dummy_growth
  if (!is.null(D)) {
    last <- matrix(colSums(D), h, ncol(D), byrow = TRUE, dimnames = list(NULL, colnames(D)))
    out <- cbind(out, last)
  }
  out
}

arima_polys <- function(fit) {
  cf <- stats::coef(fit)
  get <- function(prefix, k) if (k > 0) unname(cf[paste0(prefix, 1:k)]) else numeric(0)
  p <- fit$arma[1]; q <- fit$arma[2]; P <- fit$arma[3]; Q <- fit$arma[4]
  ar_poly <- polymul(c(1, -get("ar", p)), seasonal_poly(-get("sar", P)))
  ma_poly <- polymul(c(1,  get("ma", q)), seasonal_poly( get("sma", Q)))
  delta <- if (is.null(fit$dummy_growth)) numeric(0) else unname(cf[colnames(fit$dummy_growth)])
  list(a = -ar_poly[-1], m = ma_poly[-1], mu = unname(cf["drift"]), delta = delta)
}

# BLOC 9 – arima_paths() avec plusieurs dummies
# Copie de arima_paths (R/models.R, l. 167-188) : c'est la prévision codée à la main (et les simulations).
# Pour lancer la récurrence, elle a besoin de la croissance passée "nettoyée" : croissance observée - drift - effet des dummies.
# Seul ce nettoyage change : avant, delta x D (une dummy) ; maintenant, somme des delta_k x D_k (une colonne par dummy),
# calculée par le produit matriciel %*%. Sans dummy, l'effet vaut 0. Le reste de la fonction est identique.
arima_paths <- function(fit, y, h, shocks = matrix(0, h, 1)) {
  pl <- arima_polys(fit)
  dummy_effect <- if (is.null(fit$dummy_growth)) 0 else drop(fit$dummy_growth[-1, , drop = FALSE] %*% pl$delta)
  x_hist <- diff(y) - pl$mu - dummy_effect
  e_hist <- as.numeric(stats::residuals(fit))[-1]
  n_x <- length(x_hist); N <- ncol(shocks)
  P <- length(pl$a); Q <- length(pl$m)
  X <- matrix(c(x_hist, rep(0, h)), n_x + h, N)
  E <- matrix(c(e_hist, rep(0, h)), n_x + h, N)
  E[n_x + 1:h, ] <- shocks
  for (j in 1:h) {
    t  <- n_x + j
    ar <- if (P > 0) colSums(pl$a * X[t - seq_len(P), , drop = FALSE]) else 0
    ma <- if (Q > 0) colSums(pl$m * E[t - seq_len(Q), , drop = FALSE]) else 0
    X[t, ] <- ar + E[t, ] + ma
  }
  dy <- X[n_x + 1:h, , drop = FALSE] + pl$mu
  y[length(y)] + matrix(apply(dy, 2, cumsum), h, N)
}

# BLOC 10 – Vérification : notre prévision codée à la main = predict() de R ?
# Pour chacun des 3 blocs, on calcule la prévision sur 12 trimestres de deux façons :
# avec notre arima_paths() (la boucle à la main), et avec predict(), la commande toute faite de R, nourrie par arima_newxreg().
# On affiche le plus grand écart entre les deux. On attend un nombre minuscule (de l'ordre de 1e-13) : c'est juste l'arrondi de l'ordinateur.
sapply(names(fits_dum$arima), function(b) {
  f <- fits_dum$arima[[b]]
  y <- fits_dum$adj[[b]]$sa
  max(abs(arima_paths(f, y, 12) - predict(f, n.ahead = 12, newxreg = arima_newxreg(f, length(y), 12))$pred))
})

# BLOC 11 – Effet des dummies sur la prévision de l'inflation totale
# forecast_point() de l'équipe fait toute la prévision : les 4 blocs, la saisonnalité X-13 et l'agrégation avec les poids.
# Elle utilise maintenant nos fonctions des blocs 6 à 9. On la lance avec les modèles de l'équipe (sans nos dummies),
# puis avec nos dummies, et on compare l'inflation totale sur un an (en %) trimestre par trimestre.
fc_equipe <- forecast_point(q, 12, specs_equipe)
fc_dum    <- forecast_point(q, 12, specs_dum)
data.frame(date = fc_dum$dates, equipe = round(fc_equipe$headline, 2), dummies = round(fc_dum$headline, 2))
