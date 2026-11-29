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