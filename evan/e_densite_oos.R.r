# BLOC 1 – Préparation
# On ouvre les packages, puis on lit deux fichiers produits par le code de l'équipe :
#   - eval_forecasts.csv (06) : les prévisions faites dans le passé ("model") et ce qui s'est vraiment passé ("actual"),
#     pour chaque origine (2012Q4 -> 2026Q2) et chaque horizon h = 1, ..., 12 ;
#   - forecast_headline.csv (05) : notre prévision actuelle ("point") et la densité in-sample (q5, ..., q95).
library(here)
library(tidyverse)
oos <- read_csv(here("output", "eval_forecasts.csv"), show_col_types = FALSE)
fc  <- read_csv(here("output", "forecast_headline.csv"), show_col_types = FALSE)

# BLOC 2 – Les erreurs de prévision passées, horizon par horizon
# Erreur = valeur observée - valeur prévue. On garde seulement les prévisions dont on connaît déjà le résultat (actual non NA).
# Pour chaque horizon h, on calcule : n = nombre d'erreurs, la moyenne (proche de 0 si pas de biais),
# et sigma_oos = racine de la moyenne des erreurs au carré (= RMSE, la racine du MSFE). C'est l'écart-type de la densité OOS :
# comme la prévision n'est pas biaisée (test de biais du 06), la moyenne des erreurs au carré mesure leur variance.
erreurs <- oos %>% filter(!is.na(actual)) %>% mutate(e = actual - model)
sigma_oos <- erreurs %>% group_by(h) %>% summarise(n = n(), moyenne = mean(e), sigma_oos = sqrt(mean(e^2)))
sigma_oos

# BLOC 2 – Les erreurs de prévision passées, horizon par horizon
# Erreur = valeur observée - valeur prévue. On garde seulement les prévisions dont on connaît déjà le résultat (actual non NA).
# Pour chaque horizon h, on calcule : n = nombre d'erreurs, la moyenne (proche de 0 si pas de biais),
# et sigma_oos = racine de la moyenne des erreurs au carré (= RMSE, la racine du MSFE). C'est l'écart-type de la densité OOS :
# comme la prévision n'est pas biaisée (test de biais du 06), la moyenne des erreurs au carré mesure leur variance.
erreurs <- oos %>% filter(!is.na(actual)) %>% mutate(e = actual - model)
sigma_oos <- erreurs %>% group_by(h) %>% summarise(n = n(), moyenne = mean(e), sigma_oos = sqrt(mean(e^2)))
sigma_oos

# BLOC 3 – Densité out-of-sample et comparaison avec la densité in-sample
# Densité OOS à l'horizon h : N(prévision actuelle ; sigma_oos(h)^2). Comme pour toute loi normale,
# l'intervalle à 90 % est prévision ± 1,645 x sigma_oos (1,645 = quantile à 95 % de la loi normale).
# On compare sa largeur à celle de l'intervalle in-sample (05) : demi-largeur = (q95 - q5) / 2.
# ratio > 1 : les vraies erreurs passées sont plus grandes que ce que le modèle prévoit (le modèle sous-estime son incertitude).
dens <- fc %>% mutate(h = row_number()) %>% select(date, h, point, q5, q95) %>% left_join(sigma_oos, by = "h") %>%
  mutate(oos_q5 = point - 1.645 * sigma_oos, oos_q95 = point + 1.645 * sigma_oos,
         demi_in = (q95 - q5) / 2, demi_oos = 1.645 * sigma_oos, ratio = demi_oos / demi_in)

# BLOC 4 – Graphique : les deux densités superposées
# Deux bandes à 90 % autour de la même prévision ponctuelle (ligne noire) :
# la bande claire = out-of-sample (erreurs passées), la bande foncée = in-sample (modèle, 05).
# Les lignes pointillées marquent la zone de stabilité des prix de la BNS (0 à 2 %).
# ggsave() enregistre le graphique dans ton dossier evan/ pour le rapport ou la réunion.
graphe_oos <- ggplot(dens, aes(date)) +
  geom_ribbon(aes(ymin = oos_q5, ymax = oos_q95, fill = "Out-of-sample (erreurs passées)"), alpha = 0.35) +
  geom_ribbon(aes(ymin = q5, ymax = q95, fill = "In-sample (modèle)"), alpha = 0.6) +
  geom_line(aes(y = point), linewidth = 0.9) +
  geom_hline(yintercept = c(0, 2), linetype = "dashed", colour = "grey40") +
  scale_fill_manual(values = c("In-sample (modèle)" = "#1F4E79", "Out-of-sample (erreurs passées)" = "#9DC3E6")) +
  labs(title = "Inflation IPC sur un an : densité in-sample vs out-of-sample (intervalles à 90 %)",
       x = NULL, y = "%", fill = NULL) +
  theme_minimal() + theme(legend.position = "bottom")
graphe_oos
ggsave(here("evan", "densite_oos_vs_in.png"), graphe_oos, width = 8, height = 5)

# BLOC 5 – D'où vient la largeur ? Test sans la période d'inflation 2021-2023
# On recalcule sigma_oos en excluant les prévisions dont la date visée ("target") tombe entre 2021Q1 et 2023Q4.
# On compare au sigma_oos complet : si l'écart est grand, la largeur de la densité OOS vient surtout de ce choc.
# Ce n'est qu'un diagnostic : la densité finale garde toutes les erreurs.
sigma_sans <- erreurs %>% filter(target < as.Date("2021-01-01") | target > as.Date("2023-10-01")) %>%
  group_by(h) %>% summarise(n_sans = n(), sigma_sans = sqrt(mean(e^2)))
left_join(sigma_oos, sigma_sans, by = "h") %>% select(h, n, sigma_oos, n_sans, sigma_sans) %>% mutate(across(where(is.double), ~ round(.x, 2)))