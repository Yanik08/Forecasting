# BLOC 1 – Préparation : les prévisions passées des deux versions, avec leurs erreurs
# - fixe : prévisions du 06 de l'équipe (ordres fixes, avec dummies) ; on garde aussi l'inflation et le Brent à l'origine
#   (pi_origin, brent_yy_origin), nécessaires à l'efficience forte ;
# - bic  : tes prévisions avec les ordres choisis par BIC à chaque origine (evan/eval_forecasts_bic.csv).
# Les deux sont réunies dans un seul tableau, avec une colonne "version", et l'erreur e = observé - prévu.
library(here)
library(tidyverse)
library(sandwich)
source(here("R", "models.R"))
fixe <- read_csv(here("output", "eval_forecasts.csv"), show_col_types = FALSE) %>%
  select(origin, h, target, prevu = model, pi_origin, brent_yy_origin, actual)
bic  <- read_csv(here("evan", "eval_forecasts_bic.csv"), show_col_types = FALSE) %>%
  select(origin, h, prevu = model_bic) %>% left_join(fixe %>% select(-prevu), by = c("origin", "h"))
prev <- bind_rows(fixe = fixe, bic = bic, .id = "version") %>% filter(!is.na(actual)) %>% mutate(e = actual - prevu)
count(prev, version)

# BLOC 2 – La dernière erreur connue à l'origine (pour l'efficience forte)
# L'efficience forte teste si l'erreur était prévisible avec l'information disponible à l'origine,
# y compris la dernière erreur DÉJÀ observée : celle de la prévision à h trimestres faite h trimestres plus tôt
# (sa date visée est l'origine elle-même, donc son résultat est connu). C'est la même définition que le 06.
# %m-% recule de 3 x h mois ; les h premières origines n'ont pas de dernière erreur connue (NA).
prev <- prev %>% mutate(origin_prev = origin %m-% months(3 * h)) %>%
  left_join(prev %>% select(version, origin_prev = origin, h, e_lag = e), by = c("version", "origin_prev", "h")) %>%
  select(-origin_prev)

# BLOC 3 – Les 4 tests du cours, par version et par horizon (mêmes formules que le 06, avec les fonctions de l'équipe)
#   Mincer-Zarnowitz : observé = a + b x prévu ; H0 : a = 0 et b = 1 -> test de Wald avec écarts-types Newey-West (wald_hac)
#   Biais : e = tau ; H0 : tau = 0
#   Efficience forte : e = b0 + b1 prévu + b2 inflation à l'origine + b3 Brent à l'origine + b4 dernière erreur ; H0 : tous = 0
#   Efficience faible : les erreurs sont au plus un MA(h-1) (Ljung-Box sur les résidus d'un MA(h-1), weak_efficiency_p)
# group_modify() applique ces 4 tests à chaque couple (version, h) : 2 x 12 = 24 lignes.
tests <- prev %>% group_by(version, h) %>% group_modify(function(d, key) {
  h <- key$h
  mz    <- lm(actual ~ prevu, data = d)
  biais <- lm(e ~ 1, data = d)
  forte <- lm(e ~ prevu + pi_origin + brent_yy_origin + e_lag, data = d)
  tibble(n = nrow(d), erreur_moy = mean(d$e), mz_alpha = coef(mz)[[1]], mz_beta = coef(mz)[[2]],
         mz_p = wald_hac(mz, diag(2), c(0, 1), h), biais_p = wald_hac(biais, matrix(1), 0, h),
         forte_p = wald_hac(forte, diag(5), rep(0, 5), h), faible_p = weak_efficiency_p(d$e, h))
}) %>% ungroup()
tests %>% arrange(h, version) %>% mutate(across(where(is.double), ~ round(.x, 3))) %>% print(n = 24)

# BLOC 4 – Quelle information rend les erreurs prévisibles ? (efficience forte, détail par variable)
# Pour 3 horizons (1 trimestre, 1 an, 2 ans), version à ordres fixes, on ré-estime la régression de l'efficience forte
# et on affiche chaque coefficient avec sa t-stat Newey-West (coefficient / écart-type HAC).
# |t| > 2 : cette variable "prédit" l'erreur -> c'est elle qui fait rejeter l'efficience forte.
# Lecture du signe : coefficient > 0 sur pi_origin = quand l'inflation est haute à l'origine, on sous-estime la suite.
map_dfr(c(1, 4, 8), function(hh) {
  d   <- filter(prev, version == "fixe", h == hh)
  fit <- lm(e ~ prevu + pi_origin + brent_yy_origin + e_lag, data = d)
  se  <- sqrt(diag(NeweyWest(fit, lag = hh - 1, prewhite = FALSE, adjust = TRUE)))
  tibble(h = hh, variable = names(coef(fit)), coef = coef(fit), t_hac = coef(fit) / se)
}) %>% mutate(across(where(is.double), ~ round(.x, 2))) %>% print(n = 15)

# BLOC 5 – Les erreurs dans le temps (h = 1 et h = 4, ordres fixes)
# Chaque point = l'erreur d'une prévision, placée à sa date visée (target). Ligne à 0 = prévision parfaite.
# Si les erreurs forment de longues séries du même signe (par ex. toutes positives en 2021-2023 = sous-estimation),
# c'est ce qui fait rejeter l'efficience faible (erreurs qui s'enchaînent). La zone grise marque 2021-2023.
graphe_erreurs <- prev %>% filter(version == "fixe", h %in% c(1, 4)) %>%
  ggplot(aes(target, e)) +
  annotate("rect", xmin = as.Date("2021-01-01"), xmax = as.Date("2023-12-31"), ymin = -Inf, ymax = Inf, alpha = 0.15) +
  geom_hline(yintercept = 0) + geom_line(colour = "#1F4E79") + geom_point(colour = "#1F4E79", size = 1) +
  facet_wrap(~ paste("h =", h), ncol = 1) +
  labs(title = "Erreurs de prévision passées (observé - prévu)", x = "Date visée", y = "Points de %") +
  theme_minimal()
graphe_erreurs
ggsave(here("evan", "erreurs_dans_le_temps.png"), graphe_erreurs, width = 8, height = 5)