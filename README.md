# Deep Reinforcement Learning in Trading Environment

Projet académique en binôme — Albert School · MSA-DAT07-07.

**Etat au 30 novembre 2026 - Version 2.16 - E12 terminee :** 51 configurations, 487 entrainements, 38 960 000 interactions hors smoke tests, 134 graphiques, 225/225 tests locaux. E5d final : +8.927 %, marche +21.12 %, exces -12.193 points. Artefacts officiels inchanges. Prochain jalon : audit d'integration et E13.

- [Contexte, consignes et protocole](CONTEXT.md)
- [Avancement et journal expérimental](AVANCEMENT.md)
- [Analyse complémentaire plan](Analyse%20compl%C3%A9mentaire%20plan.md)

### Bilan consolidé des phases 1 à 5 — 28 novembre 2026

**Chiffres clés.** 9 672 bougies brutes horaires, dont 168 de préchauffage, 8 760 autorisées pour l'entraînement et 744 réservées au test officiel. 19 configurations B0–E7, 57 entraînements initiaux, 45 entraînements supplémentaires sur trois fenêtres, soit 102 entraînements complets et 8 160 000 interactions hors smoke tests. Budget constant de 80 000 interactions par entraînement, 19 751 mises à jour de l'optimiseur ; trois graines 42, 43, 44. Le dernier contrôle local donne 44 tests réussis en 2,09 s et Ruff conforme.

| Phase | Travail et preuve | Enseignement |
|---|---|---|
| 1 | Analyse du notebook, des cours et TD ; cadrage, exigences et livrables | Deux algorithmes du TD3, validation chronologique interne, test officiel séparé |
| 2 | Pipeline OHLCV, cinq variables causales, contrôle des heures et séparation ; 10 tests, commit 3dda73b | Éviter les fuites temporelles ; dates et index vérifiés |
| 3 | DQN, replay buffer, réseau cible, agents simples, boucle d'entraînement ; 15 tests, smoke 1 200 interactions, commit c4cbd5e | Une implémentation fonctionnelle n'est pas une preuve de performance |
| 4 | B0, trois entraînements et CSV, commit 422284b | Rendement V4 -1,6533 %, changements d'action moyens 135,67 ; diagnostic de la sensibilité aux graines |
| 5A | E1 à E7, 18 variantes et 54 entraînements en plus de B0 ; 37 tests avant robustesse | Double DQN et exploration E5d améliorent la moyenne V4 ; plusieurs modifications dégradent les résultats |
| 5B | 4 fenêtres, 45 nouveaux entraînements, 4 smoke tests et 7 nouveaux tests ; commit 1a8b29c ; PR #3 fusionnée en d759948 | E5d meilleure moyenne parmi les cinq candidates apprenantes ; Short reste supérieur |

#### Tableau de synthèse des 19 configurations sur V4

Moyenne et écart-type échantillonnal en points de pourcentage (trois graines), changements d'action moyens. Les variantes E2 à E6 sont comparées à E1 ; E7 combine deux changements. Source : [CSV de synthèse intégral](results/B0_E1_E2_E3_E4_E5_E6_E7_summary.csv), [résultats individuels](results/B0_E1_E2_E3_E4_E5_E6_E7_comparison.csv).

| Configuration | Facteur étudié | Rendement moyen (%) | Écart-type (pts) | Changements d'action |
|---|---|---:|---:|---:|
| B0 | DQN de référence | -1,6533 | 3,2362 | 135,67 |
| E1 | Double DQN seul | 1,9333 | 5,8554 | 25,00 |
| E2 | Momentum causal 6/24/168 h | -0,0633 | 5,0857 | 28,33 |
| E3a | LR 0,00001 | -7,2333 | 1,7005 | 351,00 |
| E3b | LR 0,00005 | -4,1233 | 3,2026 | 247,33 |
| E3c | LR 0,0005 | 0,9400 | 1,5138 | 8,00 |
| E3d | LR 0,001 | 0,5033 | 1,7782 | 1,00 |
| E4a | Largeur 32 | -6,6500 | 7,2307 | 122,00 |
| E4b | Largeur 64 | -2,0667 | 2,7291 | 244,67 |
| E4c | Largeur 256 | -6,5500 | 8,2982 | 273,67 |
| E5a | Décroissance 20 000 / min 0,05 | -2,2133 | 3,4286 | 36,33 |
| E5b | Décroissance 60 000 / min 0,05 | -12,2100 | 9,5387 | 494,00 |
| E5c | Décroissance 40 000 / min 0,01 | -4,8333 | 4,1269 | 35,67 |
| E5d | Décroissance 40 000 / min 0,10 | 2,0633 | 4,6140 | 53,67 |
| E6a | Lambda 0,0001 | -1,6100 | 2,1382 | 14,67 |
| E6b | Lambda 0,0005 | -1,3933 | 3,8760 | 15,33 |
| E6c | Lambda 0,001 | -1,7433 | 1,6784 | 4,33 |
| E6d | Lambda 0,005 | -0,3100 | 0,5369 | 0,33 |
| E7 | LR 0,0005 + epsilon min 0,10 | -0,5267 | 2,3644 | 0,67 |

#### Analyse des réussites et des échecs expérimentaux

- E1 améliore B0 de 3,5867 points sur V4 mais augmente la dispersion ; le mécanisme Double DQN réduit le biais potentiel de maximisation, non mesuré directement ici.
- E2 ajoute trois horizons de momentum causal (dix entrées au lieu de sept), mais perd 1,9967 point face à E1 : information supplémentaire ne signifie pas meilleure décision.
- E3 : les deux petits LR testés sont défavorables ; 0,0005 améliore la dispersion, pas la moyenne. Le choix du LR dépend aussi du régime et de la graine.
- E4 : aucune des largeurs 32, 64, 256 ne dépasse la largeur 128. La capacité seule ne garantit pas la généralisation.
- E5 : E5d améliore E1 de seulement 0,1300 point sur V4 ; E5b est la moins performante des 19 configurations (-12,21 %). L'exploration agit pendant l'apprentissage, pas pendant la validation greedy.
- E6 : la pénalité supplémentaire sur la variation de position réduit les changements d'action, mais dégrade le rendement moyen face à E1. E6d apprend souvent à rester en cash ; la pénalité n'est ni un frais réel ni une perte financière.
- E7 : la combinaison LR 0,0005 et epsilon min 0,10 ne cumule pas les gains ; interaction moyenne -1,5967 point sur V4. Les politiques constantes constituent un avertissement sur la capacité d'adaptation.
- Robustesse : E5d passe de -11,2675 % (B0) à +0,2842 % en moyenne des quatre fenêtres, soit +11,5517 points ; excès moyen sur le marché +4,2492 points ; changements d'action 239,1667 → 90,0833 (réduction d'environ 62,3 %). Dispersion entre essais 9,7478 points et entre moyennes de fenêtres 2,9954 points, meilleur essai +17,88 %, pire -23,00 %, 7/12 positifs et 7/12 strictement au-dessus du marché. Short +3,9550 %, Cash 0 %, Buy & Hold -3,9750 %, Random -7,8117 %. Il n'est pas démontré que le RL domine les règles simples.

#### Incidents techniques, corrections et contrôles

| Observation | Correction / contrôle | Statut |
|---|---|---|
| Ruff I001 (imports) et RUF059 (variable inutilisée) dans test TradingEnv | Correction des imports et de la variable, nouveau lint et 10 tests | Résolu, phase 2 |
| Comparaison de non-régression E6 : E1 ne comportait pas encore le repère Short | Comparer les quatre agents communs, vérifier Short séparément ; contrôle lambda nul réussi | Résolu |
| Risque de modifier les expériences historiques en introduisant les fenêtres | V4 par défaut, sept tests de dates et d'intégrité, reproduction du smoke E7 avec CSV identiques à tolérance numérique près | Validé |
| Avertissements LF/CRLF lors de git add (28 novembre) | Conversion de fins de ligne annoncée par Git ; diff --cached --check, commit et push réussis | Non bloquant |
| Comparaisons biaisées par répétition des références ou horizons inégaux | Déduplication par fenêtre/graine/agent, vérification des transitions, comptes d'actions, absence d'arrêt anticipé sur les 108 lignes agrégées | Validé |

Aucune erreur d'exécution bloquante n'est rapportée lors de la dernière publication. Les résultats négatifs des expériences ne sont pas des bugs : ils sont conservés pour étayer le raisonnement scientifique. Les tests fonctionnels ne démontrent pas la rentabilité du modèle.

#### Limites méthodologiques et reproductibilité

Les moyennes sont arithmétiques, pas des rendements composés. Les trois graines d'une fenêtre rejouent les mêmes prix ; les 12 valeurs par configuration ne constituent pas 12 marchés indépendants. V1–V3 étaient dans l'entraînement des expériences précédentes : robustesse rétrospective, pas test indépendant de la recherche d'hyperparamètres. L'écart-type des rendements finaux n'est pas la volatilité horaire du portefeuille ; le nombre de changements d'action n'est pas le turnover monétaire ni le montant des frais. Les résultats du simulateur ne garantissent pas un rendement réel. Aucun résultat de performance sur le test officiel n'a été utilisé pour sélectionner le modèle.

Depuis la racine du dépôt et avec les dépendances et données préparées :

```bash
uv run ruff check src tests
uv run python -m pytest -q
uv run python -m src.analyze_robustness
```

L'analyse relit les CSV historiques, sans réentraîner les agents. Les agrégats [R_comparison.csv](results/R_comparison.csv), [R_baselines.csv](results/R_baselines.csv), [R_by_window.csv](results/R_by_window.csv) et [R_ranking.csv](results/R_ranking.csv) sont publiés. Les 108 lignes et les statistiques ont été recalculées depuis les fichiers distants ; les entraînements eux-mêmes ont été exécutés localement, non reproduits indépendamment à distance. Le commit d'intégration scientifique est `d759948` (435 fichiers).

## 1. Objectif et livrables

Développer un agent de Deep Reinforcement Learning (DRL) qui choisit une exposition au BTC/USDT chaque heure dans un environnement de trading simulé. Le travail consiste à implémenter un ou deux algorithmes vus en cours, entraîner une baseline, analyser ses limites, puis mesurer les effets d'améliorations motivées par les observations. Il ne s'agit pas de passer des ordres réels.

Le notebook de référence est `Project_Instruction_New_Class.ipynb`. Les consignes sont détaillées dans [CONTEXT.md](CONTEXT.md).

| Critère | Pondération |
|---|---:|
| Implémentation | 25 % |
| Optimisation et analyse comparative | 50 % |
| Présentation | 25 % |

Livrables : code (scripts Python ou notebooks), fichier `evaluation_results.csv` généré pour l'agent final avec la fonction fournie par l'enseignant, et présentation commune de 10 minutes maximum suivie de questions. Le code et le CSV doivent être remis avant le passage à la dernière séance. Aucun rapport écrit demandé. Bonus de 10 % sur la note du projet pour les trois meilleures équipes ; formule exacte du classement non précisée.

## 2. Reproduire la préparation des données

### Prérequis

Git, uv, Python 3.12, accès Internet pour l'installation et le téléchargement initial. Les versions sont définies dans `pyproject.toml` et verrouillées dans `uv.lock`. PyTorch 2.9.1 complète les bibliothèques du notebook ; l'environnement peut être utilisé sur CPU. Sous Windows x86-64, la source PyTorch configurée est la distribution CUDA 12.8.

### Installation

Depuis un terminal, avec un accès autorisé à ce dépôt privé :

```bash
git clone https://github.com/Charles-Scannavino/Project_Reinforcement_Learning.git
cd Project_Reinforcement_Learning
uv python install 3.12
uv sync --locked
uv run python --version
```

### Téléchargement et prétraitement

```bash
uv run python src/prepare_data.py
uv run python src/split_data.py
uv run python -m src.prepare_momentum
```

Le premier script reprend le pipeline du notebook officiel : téléchargement des bougies OHLCV horaires via l'API publique Binance (sans clé), pagination, validation de l'historique, cache daté, calcul des variables explicatives et séparation entraînement/test. Il contrôle la continuité des dates, les doublons, les valeurs finies et la cohérence des prix et volumes.

Le second script divise l'historique d'entraînement en deux ensembles chronologiques pour sélectionner les variantes sans utiliser le test officiel.

| Ensemble | Début inclus (UTC) | Fin exclue (UTC) | Bougies | Fichier |
|---|---|---|---:|---|
| Historique brut, préchauffage compris | 2025-08-10 | 2026-09-17 | 9 672 | `data/binance-BTCUSDT-1h-20250810-20260917.pkl` |
| Historique complet d'entraînement | 2025-08-17 | 2026-08-17 | 8 760 | `data/processed/train.pkl` |
| Entraînement interne | 2025-08-17 | 2026-07-17 | 8 016 | `data/processed/train_inner.pkl` |
| Validation interne | 2026-07-17 | 2026-08-17 | 744 | `data/processed/validation.pkl` |
| Test officiel | 2026-08-17 | 2026-09-17 | 744 | `data/processed/evaluation.pkl` |

Les 168 bougies de préchauffage précèdent l'entraînement. Les ensembles préparés contiennent 11 colonnes. Les données sont générées localement et ne sont pas versionnées. Le découpage interne est un choix méthodologique à confirmer en binôme ; la fenêtre officielle est imposée. Toute normalisation doit être ajustée sur l'entraînement interne uniquement.

### Contrôles

Après génération des données :

```bash
uv run ruff check src tests
uv run python -m pytest -v
```

Résultat vérifié le 27 novembre : **10 tests réussis**, aucune erreur Ruff, aucune heure manquante, aucun doublon et aucun chevauchement des périodes. Les quatre scripts et tests ont été publiés au commit `3dda73b`. Ces tests ne garantissent pas à eux seuls l'absence de fuite dans les futurs entraînements.

## 3. Environnement de décision

La simulation utilise Gym Trading Env avec une observation de sept valeurs : cinq variables de marché et deux variables dynamiques du portefeuille.

| Variable | Calcul |
|---|---|
| `feature_close` | Variation relative de la clôture depuis l'heure précédente |
| `feature_open` | Ouverture / clôture |
| `feature_high` | Plus haut / clôture |
| `feature_low` | Plus bas / clôture |
| `feature_volume` | Volume / maximum glissant sur 168 heures |
| Dernière position | Dernière position choisie |
| Position réelle | Exposition effective du portefeuille |

L'agent retourne un indice entier de 0 à 4.

| Indice | Position cible |
|---:|---|
| 0 | -100 % (short) |
| 1 | 0 % (cash) |
| 2 | +50 % |
| 3 | +100 % |
| 4 | +200 % (levier) |

Frais de transaction : 0,01 %. Intérêt d'emprunt : 0,0003 % par heure. Récompense initiale : logarithme du ratio de la valeur du portefeuille entre deux pas, après coûts, soit $r_t=\ln(V_t/V_{t-1})$. Un épisode s'arrête sur `terminated` ou `truncated`. Le nombre de pas effectivement joués peut différer du nombre de bougies.

## 4. Phase 3 — Implémentation de la baseline (validée)

Le DQN du TD3 est le point de départ retenu pour B0 : un réseau estime les cinq valeurs Q, un replay buffer fournit des mini-lots et un réseau cible stabilise les mises à jour. En entraînement, la politique est epsilon-greedy ; en validation, `choose_action_eval(state)` retourne l'indice de la valeur Q maximale sans modifier les poids.

Configuration B0 exécutée :

| Paramètre | Valeur proposée |
|---|---|
| Réseau | 7 → 128 → 128 → 5, ReLU |
| Optimiseur / perte | Adam / MSE |
| Taux d'apprentissage / gamma | 0,0001 / 0,99 |
| Replay buffer / mini-lot | 50 000 / 64 |
| Synchronisation cible | Toutes les 250 mises à jour |
| Préremplissage / fréquence | 1 000 interactions / une mise à jour toutes les 4 interactions |
| Exploration | Epsilon de 1 à 0,05 sur 40 000 interactions après préremplissage |

Les références non apprenantes (Random, Buy & Hold, Cash, Short depuis E2) fournissent un repère descriptif ; elles ne remplacent pas la baseline DRL entraînée. La position initiale nulle est utilisée pour les comparaisons internes, et la configuration officielle sera conservée pour la remise.

Fichiers implémentés au commit `c4cbd5e` : `src/trading_env.py`, `src/agents/dqn.py`, `src/agents/baselines.py`, `src/validation.py`, `src/train.py`, `tests/test_dqn.py`.

Le DQN utilise un buffer circulaire NumPy, un réseau cible figé entre synchronisations et une cible de Bellman masquée à la fin de la fenêtre. `make_env` refuse le test officiel. Les cinq nouveaux tests couvrent le réseau, le buffer, la mise à jour du réseau cible, la sélection d'action et le refus du split officiel. Dernière vérification locale : 15/15 tests en 2,05 s ; Ruff sans erreur.

## 5. Phase 4 — Entraînement et validation (exécutée)

Après la préparation des données, depuis la racine :

```bash
uv run python -m src.train --steps 1200 --seed 42 --device cpu --run-id B0_smoke_seed42
uv run python -m src.train --steps 80000 --seed 42 --device cpu --run-id B0_cpu_seed42
uv run python -m src.train --steps 80000 --seed 43 --device cpu --run-id B0_cpu_seed43
uv run python -m src.train --steps 80000 --seed 44 --device cpu --run-id B0_cpu_seed44
```

Chaque identifiant doit être inédit localement. Les scripts écrivent `results/<run-id>/{config.json,training.csv,validation.csv}` et `models/<run-id>/dqn.pt`. Le smoke test (1 200 pas, 51 mises à jour) a donné +2,73 % sur la validation, dont 729 actions à +200 % et 14 à -100 % ; ce n'est pas une preuve de robustesse.

### Résultats B0 — validation interne du 17 juillet au 17 août 2026 (fin exclue)

| Graine | Rendement DQN | Excès vs marché | Changements d'action | Comptages (indices 0, 1, 2, 3, 4) |
|---|---:|---:|---:|---|
| 42 | -4,94 % | -3,40 pts | 405 | 0, 527, 213, 3, 0 |
| 43 | +1,53 % | +3,07 pts | 1 | 743, 0, 0, 0, 0 |
| 44 | -1,55 % | -0,01 pt | 1 | 0, 0, 0, 743, 0 |

Moyenne DQN : -1,6533 %, écart-type échantillonnal (n-1) : 3,2362 points ; excès moyen : -0,1133 point. Marché : -1,54 % ; Buy & Hold : -1,55 % ; Cash : 0 % ; Random moyen : -13,4133 %. Chaque validation rejoue les mêmes 743 transitions (744 bougies) ; aucune fin anticipée. Les graines ne constituent pas des périodes de marché indépendantes. B0 est meilleur que Random mais ne dépasse ni Cash ni le marché en moyenne. Les graines 43 et 44 donnent des politiques constantes opposées ; la graine 42 change souvent d'action. La faible MSE n'établit pas la qualité de la stratégie. Une surestimation de Q ou un effet des coûts reste une hypothèse, pas une cause démontrée.

Les trois exécutions locales du 27 novembre ont terminé 80 000 interactions chacune, 19 751 mises à jour et 79 synchronisations du réseau cible. Neuf épisodes complets de 8 015 pas et un épisode partiel de 7 865 pas par graine. Les neuf fichiers de résultats B0 (configurations, historiques et validations des trois graines) ont été publiés sur main au commit `422284b`. Leur contenu a été vérifié sur GitHub : paramètres identiques hors graine, 80 000 interactions et 19 751 mises à jour par exécution, rendements et comptages d'actions conformes aux résultats ci-dessus. Les poids restent locaux et peuvent être régénérés avec les commandes d'entraînement. Le smoke test est déjà versionné au commit `c4cbd5e`. Aucune mesure de performance sur le test officiel.

Les trois répertoires B0 complets contiennent chacun `config.json`, `training.csv` et `validation.csv` : [graine 42](results/B0_cpu_seed42/validation.csv), [graine 43](results/B0_cpu_seed43/validation.csv), [graine 44](results/B0_cpu_seed44/validation.csv).

## 6. Phase 5 — Optimisation expérimentale (terminée)

Partir d'une observation mesurable de B0 ; isoler un facteur modifié et comparer les résultats avec les mêmes dates, graines, coûts et budgets. Pistes : Double DQN pour la surestimation de Q, réglage du taux d'apprentissage ou du réseau cible, normalisation, variables causales supplémentaires, pénalité de changement de position si les coûts pénalisent les résultats. Les choix seront justifiés par les résultats, y compris les essais infructueux. Première expérience E1 réalisée : Double DQN, à paramètres, graines et budget identiques à B0. Ne pas sélectionner une variante sur le test officiel.

### E1 — Double DQN

Le DQN sélectionne et évalue la prochaine action avec le réseau cible. Double DQN sélectionne avec le réseau principal et évalue avec le réseau cible. La classe `DoubleDQNAgent` spécialise `next_q_values` ; le DQN reste disponible par défaut.

```bash
uv run python -m src.train --algorithm ddqn --steps 1200 --seed 42 --device cpu --run-id E1_smoke_seed42
uv run python -m src.train --algorithm ddqn --steps 80000 --seed 42 --device cpu --run-id E1_ddqn_seed42
uv run python -m src.train --algorithm ddqn --steps 80000 --seed 43 --device cpu --run-id E1_ddqn_seed43
uv run python -m src.train --algorithm ddqn --steps 80000 --seed 44 --device cpu --run-id E1_ddqn_seed44
```

| Graine | B0 DQN | E1 Double DQN | Gain (points) | Changements B0 → E1 | Comptages E1 (indices 0 à 4) |
|---|---:|---:|---:|---:|---|
| 42 | -4,94 % | -3,71 % | +1,23 | 405 → 43 | 12, 712, 9, 0, 10 |
| 43 | +1,53 % | +1,53 % | 0,00 | 1 → 1 | 743, 0, 0, 0, 0 |
| 44 | -1,55 % | +7,98 % | +9,53 | 1 → 31 | 688, 2, 1, 11, 41 |
| Moyenne | -1,6533 % | +1,9333 % | +3,5867 | 135,67 → 25 | — |

Écart-type échantillonnal des rendements : 3,2362 → 5,8554 points. Excès moyen sur le marché : -0,1133 → +3,4733 points. Changements d'action moyens : -81,57 %. E1 améliore deux graines et égale la troisième, mais ne réduit pas la dispersion des rendements. Les politiques restent concentrées (Cash pour 42, Short pour 43 et 44). Les résultats ne démontrent ni une réduction effective de la surestimation Q, ni une robustesse sur d'autres régimes de marché. Le nombre de changements d'action ne mesure pas directement les coûts effectifs.

Le code et les 15 fichiers de résultats E1 (12 fichiers des quatre exécutions, trois CSV comparatifs) sont versionnés au commit `1c2e7ce`. Les configurations des trois exécutions complètes correspondent exactement à B0 hors champ `algorithm` ajouté. Chaque graine a réalisé 80 000 interactions, 19 751 mises à jour et 743 transitions de validation sans liquidation. Derniers contrôles locaux : 16/16 tests en 1,97 s, Ruff conforme. Le smoke test E1 (1 200 interactions, 51 mises à jour) donne +1,53 % avec une position short constante. Les résultats et le code publiés ont été contrôlés sur GitHub, sans réexécution indépendante.

**Décision expérimentale proposée :** prendre E1 comme référence intermédiaire, garder B0 comme baseline obligatoire. E2 testera un enrichissement causal par rendements passés à 6, 24 et 168 heures, avec historique de préchauffage et dates inchangées, à paramètres et graines identiques. Ajouter un repère Short constant pour distinguer une politique apprise d'une exposition directionnelle. Ni E1 ni E2 ne sont sélectionnés sur le test officiel.

Fichiers comparatifs : [résultats individuels](results/B0_E1_comparison.csv), [statistiques](results/B0_E1_summary.csv), [écarts appariés](results/B0_E1_paired.csv).

### E2 — Momentum causal (réalisée)

Le 27 novembre 2026, la branche locale `phase-5-momentum` a été créée à partir de la version E1 validée. Les 16 tests de régression ont réussi avant les changements E2. Le script local `src/prepare_momentum.py` a généré les deux jeux enrichis avec succès (journal d'exécution communiqué) :

| Dataset local | Bougies | Colonnes | Période UTC (fin exclue) |
|---|---:|---:|---|
| train_inner_momentum.pkl | 8 016 | 14 | 17/08/2025 – 17/07/2026 |
| validation_momentum.pkl | 744 | 14 | 17/07/2026 – 17/08/2026 |

Trois variables supplémentaires : rendement passé du close à 6, 24 et 168 heures, calculé par P(t)/P(t-h)-1 à partir des bougies disponibles à la décision. Le préchauffage de sept jours permet de conserver les fenêtres initiales ; le script exclut la période officielle avant le calcul. Les fichiers de base restent inchangés. La sélection locale du jeu de variables dans `trading_env.py` et `validation.py` a été ajoutée, ainsi que `ShortAgent` dans `src/agents/baselines.py`.

L'intégration E2 est terminée : argument `--feature-set {base,momentum}`, sélection cohérente en entraînement et validation, ShortAgent et quatre tests supplémentaires. 20 tests réussis en 2,00 s et Ruff conforme d'après le dernier journal local. Code et résultats versionnés au commit `36af89c`. Les trois configurations complètes correspondent à E1 hors champ `feature_set` ajouté ; 80 000 interactions, 19 751 mises à jour et 743 transitions de validation pour chaque graine. Le smoke test E2 (1 200 interactions, 51 mises à jour) donne -0,47 %. L'entrée passe de 7 à 10 ; 384 poids supplémentaires dans la première couche. Les données enrichies restent locales et reproductibles.

| Graine | B0 DQN | E1 DDQN | E2 Momentum | E2 vs E1 (points) | E2 changements | Comptages E2 (indices 0 à 4) |
|---|---:|---:|---:|---:|---:|---|
| 42 | -4,94 % | -3,71 % | -4,24 % | -0,53 | 80 | 0, 0, 0, 703, 40 |
| 43 | +1,53 % | +1,53 % | -1,55 % | -3,08 | 1 | 0, 0, 0, 743, 0 |
| 44 | -1,55 % | +7,98 % | +5,60 % | -2,38 | 4 | 656, 0, 86, 1, 0 |
| Moyenne | -1,6533 % | +1,9333 % | -0,0633 % | -1,9967 | 28,33 | — |

E2 : gain de +1,5900 point vs B0, excès moyen +1,4767 point vs marché, écart-type échantillonnal 5,0857 points (E1 : 5,8554). E2 sous-performe E1 pour les trois graines ; la dispersion diminue légèrement mais les politiques restent concentrées. La stratégie Short constante atteint +1,53 % pour les trois graines ; E1 ne la dépasse que de +0,4033 point en moyenne. E2 n'améliore donc pas la référence E1 sur cette validation. Conserver cette expérience négative et ses résultats pour la soutenance. Les trois graines partagent la même fenêtre de marché et ne prouvent pas une généralisation. Les résultats et le code distants ont été inspectés, les tests locaux n'ont pas été réexécutés indépendamment.

### E3 — Learning rate (réalisée)

E3 a testé quatre learning rates en gardant les sept observations de base, Double DQN, les graines 42, 43, 44, 80 000 interactions et les autres paramètres d'E1. Le script `src/train.py` expose `--lr` (défaut 1e-4, valeur positive et finie), transmet la configuration effective à l'agent et l'enregistre dans config.json. Quatre smoke tests de 1 200 pas et douze entraînements complets ont réussi. Ruff conforme et 20 tests réussis en 2,01 s selon le dernier journal local. Le script comparatif local a contrôlé les douze configurations et les budgets (19 751 mises à jour par exécution). Les 53 fichiers du commit `127ebee`, le code, les CSV de synthèse et les quatre configurations de la graine 42 ont été contrôlés sur GitHub ; pas de réexécution indépendante.

| Variante | LR | Graine 42 | Graine 43 | Graine 44 | Moyenne | Écart-type (points) | Changements moyens |
|---|---:|---:|---:|---:|---:|---:|---:|
| E3a | 1e-5 | -8,91 % | -5,51 % | -7,28 % | -7,2333 % | 1,7005 | 351 |
| E3b | 5e-5 | -3,11 % | -1,55 % | -7,71 % | -4,1233 % | 3,2026 | 247,33 |
| E1 | 1e-4 | -3,71 % | +1,53 % | +7,98 % | +1,9333 % | 5,8554 | 25 |
| E3c | 5e-4 | -0,78 % | +2,07 % | +1,53 % | +0,9400 % | 1,5138 | 8 |
| E3d | 1e-3 | -1,55 % | +1,53 % | +1,53 % | +0,5033 % | 1,7782 | 1 |

Aucune variante E3 ne dépasse E1 en moyenne. E3c réduit la dispersion entre graines et les changements d'action (mais n'établit pas une réduction du risque financier). E3d adopte une action constante pour chaque graine ; E3a et E3b changent fréquemment d'action. E3c reste sous le repère Short constant (+1,53 %), tandis qu'E1 ne le dépasse que de 0,4033 point. Retenir E1 comme référence principale et E3c comme candidate secondaire. Au total : 21 entraînements complets, 1 680 000 interactions, hors smoke tests. Toutes les expériences partagent la même fenêtre de validation ; éviter de conclure à une généralisation et prévoir des fenêtres internes supplémentaires avant de figer le modèle.

### E4 — Architecture neuronale (réalisée)

E4 compare la largeur des deux couches cachées, à observations de base, DDQN, LR 1e-4, graines 42, 43, 44 et budget 80 000 interactions identiques à E1. Le script expose `--hidden-size` (entier positif, défaut 128), transmis à l'agent et enregistré dans config.json. Quatre tests supplémentaires vérifient le nombre de paramètres et les dimensions de sortie. Trois smoke tests de 1 200 interactions et neuf entraînements complets ont réussi. Dernier contrôle local : 24 tests réussis en 2,07 s et Ruff conforme. Les neuf configurations et budgets ont été contrôlés par le script local ; chaque validation couvre 743 transitions. Le commit `409e46e` contient les 42 fichiers attendus ; code, tests, CSV de synthèse et configurations/historiques de la graine 42 contrôlés sur GitHub, sans réexécution indépendante.

| Variante | Largeur | Paramètres | Graine 42 | Graine 43 | Graine 44 | Moyenne | Écart-type (points) | Changements moyens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E4a | 32 | 1 477 | -3,44 % | -14,93 % | -1,58 % | -6,6500 % | 7,2307 | 122 |
| E4b | 64 | 4 997 | -5,01 % | +0,38 % | -1,57 % | -2,0667 % | 2,7291 | 244,67 |
| E1 | 128 | 18 181 | -3,71 % | +1,53 % | +7,98 % | +1,9333 % | 5,8554 | 25 |
| E4c | 256 | 69 125 | -16,06 % | -0,78 % | -2,81 % | -6,5500 % | 8,2982 | 273,67 |

Les écarts moyens E4a/E4b/E4c vs E1 sont respectivement -8,5833, -4,0000 et -8,4833 points. Les trois variantes ont plus de changements d'action en moyenne que E1 et ne dépassent pas B0 en moyenne. Le rôle des frais reste une hypothèse à vérifier par mesure des coûts. Conserver 128 neurones par couche pour la suite, sans conclure à une supériorité générale. E1 reste référence principale et E3c candidate secondaire. Total cumulé : 30 entraînements complets, 2 400 000 interactions hors smoke tests, dix configurations, une seule fenêtre de validation interne.

### E5 — Exploration (réalisée)

E5 rend configurables `--epsilon-decay-steps` et `--epsilon-min`, défauts 40 000 et 0,05. Les variantes ne modifient qu'un paramètre d'exploration par rapport à E1 (DDQN base, largeur 128, LR 1e-4, préremplissage 1 000, graines 42, 43, 44). Six tests supplémentaires couvrent le calendrier epsilon et la préservation des défauts. Quatre smoke tests (1 200 interactions) et douze entraînements de 80 000 interactions ont réussi ; le script comparatif a vérifié configurations, 19 751 mises à jour et epsilon final. Les validations couvrent 743 transitions. Dernier journal local : 30 tests réussis en 2,04 s, Ruff conforme. Les 54 chemins du commit `7a38f75`, le code, les tests, les CSV de synthèse et les quatre configurations/historiques de la graine 42 ont été contrôlés sur GitHub, sans réexécution indépendante.

| Variante | Décroissance | Epsilon min | Graine 42 | Graine 43 | Graine 44 | Moyenne | Écart-type (points) | Changements moyens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E1 | 40 000 | 0,05 | -3,71 % | +1,53 % | +7,98 % | +1,9333 % | 5,8554 | 25 |
| E5a | 20 000 | 0,05 | -4,49 % | +1,73 % | -3,88 % | -2,2133 % | 3,4286 | 36,33 |
| E5b | 60 000 | 0,05 | -19,94 % | -1,55 % | -15,14 % | -12,2100 % | 9,5387 | 494 |
| E5c | 40 000 | 0,01 | -9,03 % | -0,78 % | -4,69 % | -4,8333 % | 4,1269 | 35,67 |
| E5d | 40 000 | 0,10 | +4,38 % | -3,25 % | +5,06 % | +2,0633 % | 4,6140 | 53,67 |

E5d devient la meilleure moyenne observée : +0,1300 point vs E1, +3,7167 points vs B0, +3,6033 points vs marché, +0,5333 point vs Short constant. Les gains appariés vs E1 sont +8,09, -4,78 et -2,92 points ; l'amélioration repose donc sur une seule graine et ne suffit pas à établir une supériorité robuste. E5b présente 741 et 740 changements d'action pour les graines 42 et 44. Conserver E1 comme référence contrôlée, E5d comme candidate provisoire en rendement et E3c comme candidate à moindre dispersion entre graines. Cumul : 14 configurations, 42 entraînements complets et 3 360 000 interactions hors smoke tests.

### E6 — Fonction de récompense (réalisée)

E6 rend configurable `--turnover-penalty` (défaut 0). À paramètres E1 constants, la récompense d'entraînement est le rendement logarithmique net du portefeuille moins lambda fois la variation absolue des positions cibles successives. La position initiale est nulle à chaque épisode. Les frais simulés et la validation économique restent inchangés. Cette pénalité modifie l'objectif d'apprentissage ; elle ne mesure pas exactement les volumes échangés ni les frais.

Cinq smoke tests (dont un contrôle à lambda nul) et douze entraînements complets à 80 000 interactions ont réussi. Le contrôle de régression compare les quatre agents historiques E1 et vérifie séparément Short, ajouté depuis E2. Il confirme l'identité des résultats du smoke test sans pénalité. Les 37 tests locaux réussissent (2,99 s) et Ruff est conforme. Le script comparatif local vérifie configurations, 19 751 mises à jour, 743 transitions de validation et égalité récompense modifiée = récompense originale − pénalité. Code et 17 exécutions sauvegardés dans `17ef004`, cinq CSV comparatifs publiés dans `0b899d9`. Les 58 chemins modifiés, code, tests, classement, statistiques et sommes de récompenses ont été contrôlés sur GitHub, sans réexécution indépendante.

| Variante | Lambda | Graine 42 | Graine 43 | Graine 44 | Moyenne | Écart-type (points) | Changements moyens |
|---|---:|---:|---:|---:|---:|---:|---:|
| E1 | 0 | -3,71 % | +1,53 % | +7,98 % | +1,9333 % | 5,8554 | 25 |
| E6a | 0,0001 | -3,10 % | -2,57 % | +0,84 % | -1,6100 % | 2,1382 | 14,67 |
| E6b | 0,0005 | +0,08 % | -5,79 % | +1,53 % | -1,3933 % | 3,8760 | 15,33 |
| E6c | 0,001 | -3,51 % | -0,17 % | -1,55 % | -1,7433 % | 1,6784 | 4,33 |
| E6d | 0,005 | 0 % | 0 % | -0,93 % | -0,3100 % | 0,5369 | 0,33 |

E6 réduit les changements d'action moyens pour chaque variante mais aucune ne dépasse E1 en rendement moyen. E6d (deux graines en Cash constant, une presque toujours Long) illustre une pénalisation excessive : la dispersion entre graines diminue, sans démontrer une amélioration du risque ou du rendement économique. Les pénalités cumulées d'E6d atteignent 156,0275 à 171,3375 sur 80 000 interactions, contre 5,2824 à 5,4328 pour E6a ; ces sommes ne sont pas des pertes financières. Conserver lambda = 0. E5d reste meilleure moyenne provisoire (+2,0633 %), E1 référence contrôlée, E3c candidate à moindre dispersion. Cumul : 18 configurations, 54 entraînements complets, 4 320 000 interactions hors smoke tests.

### E7 — Combinaison (réalisée)

E7 combine le LR 0,0005 d'E3c et l'epsilon minimal 0,10 d'E5d, avec DDQN base, largeur 128, décroissance 40 000, lambda nul et autres paramètres E1 inchangés. Aucune modification du code n'a été nécessaire. Un smoke test et trois entraînements complets (80 000 interactions par graine) ont réussi. Dernier contrôle local : 37 tests réussis en 2,10 s, Ruff conforme. Le commit `5a1e969` publie 17 nouveaux fichiers. Les chemins, les trois configurations complètes, leurs dernières lignes d'entraînement (80 000 interactions, 19 751 mises à jour, epsilon final 0,10, pénalité nulle), les résultats DDQN et les CSV de classement, statistiques et interaction ont été contrôlés sur GitHub, sans réexécution indépendante.

| Variante | LR | Epsilon min | Graine 42 | Graine 43 | Graine 44 | Moyenne | Écart-type (points) | Changements moyens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E1 | 0,0001 | 0,05 | -3,71 % | +1,53 % | +7,98 % | +1,9333 % | 5,8554 | 25 |
| E3c | 0,0005 | 0,05 | -0,78 % | +2,07 % | +1,53 % | +0,9400 % | 1,5138 | 8 |
| E5d | 0,0001 | 0,10 | +4,38 % | -3,25 % | +5,06 % | +2,0633 % | 4,6140 | 53,67 |
| E7 | 0,0005 | 0,10 | 0 % | +1,53 % | -3,11 % | -0,5267 % | 2,3644 | 0,67 |

E7 est inférieur de 2,4600 points à E1 et de 2,5900 points à E5d. Les trois politiques observées en validation sont constantes sur 743 transitions : Cash (42), Short (43), Long avec exposition 200 % (44). Le contraste d'interaction E7 − E3c − E5d + E1 vaut -7,31, +4,24 et -1,72 points par graine, soit -1,5967 point en moyenne. Il ne suggère pas de synergie moyenne sur cette fenêtre, sans permettre de conclusion statistique générale. E7 n'est pas retenue comme meilleure configuration. E5d conserve la meilleure moyenne provisoire ; E1 est la référence DDQN et E3c la candidate à moindre dispersion entre ces trois configurations. Cumul : 19 configurations, 57 entraînements complets, 4 560 000 interactions hors smoke tests.

### Validation chronologique de robustesse — phase 5B (validée et publiée)

Les trois fenêtres supplémentaires ont été implémentées avec `--window V1/V2/V3/V4`, V4 restant la fenêtre par défaut. Les scripts `src/trading_env.py`, `src/train.py`, `src/validation.py` ont été adaptés ; `tests/test_windows.py` ajoute sept tests. Toutes les dates de fin sont exclusives, en UTC. L'entraînement commence le 17 août 2025. Les nouvelles fenêtres utilisent uniquement les variables de base de `train.pkl` (pas de données de l'évaluation officielle).

| Fenêtre | Validation (2026) | Observations entraînement | Observations validation | Transitions validation |
|---|---|---:|---:|---:|
| V1 | 17 avril – 17 mai | 5 832 | 720 | 719 |
| V2 | 17 mai – 17 juin | 6 552 | 744 | 743 |
| V3 | 17 juin – 17 juillet | 7 296 | 720 | 719 |
| V4 | 17 juillet – 17 août | 8 016 | 744 | 743 |

Journal local du 28 novembre : Ruff conforme, 44 tests réussis (dernier contrôle : 2,09 s), contrôle de régression V4 réussi (configuration identique hors champ window, CSV d'entraînement et validation identiques), 4 smoke tests et 45 entraînements supplémentaires réussis. Pour B0, E1, E3c, E5d, E7, trois graines (42, 43, 44), 80 000 interactions et 19 751 mises à jour par entraînement. Aucun arrêt anticipé en validation dans les 45 nouveaux essais. Cumul : 102 entraînements complets, 8 160 000 interactions hors smoke tests, dont 45 nouveaux essais de robustesse. Le script `src/analyze_robustness.py` contrôle les 49 nouvelles exécutions, les 15 résultats historiques V4 et déduplique les références. Il produit 60 évaluations apprenantes et 48 références (108 lignes). Contrôle local `ROBUSTNESS COMPARISON OK` réussi. Code, tests, CSV publiés dans `1a8b29c` (156 chemins, 153 nouveaux fichiers). Sur GitHub, les 108 lignes agrégées, leurs horizons, leurs comptes d'actions et les statistiques des deux tables de synthèse ont été vérifiés et recalculés indépendamment ; les entraînements n'ont pas été réexécutés à distance.

| Configuration | V1 (%) | V2 (%) | V3 (%) | V4 (%) | Moyenne (%) | Écart-type (pts, n=12) | Pire essai (%) | Excès moyen (pts) | Essais positifs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B0 | -8,2167 | -24,6367 | -10,5633 | -1,6533 | -11,2675 | 12,7268 | -34,82 | -7,3025 | 2/12 |
| E1 | +1,1500 | -6,7333 | -6,8400 | +1,9333 | -2,6225 | 12,6204 | -32,73 | +1,3425 | 5/12 |
| E3c | +4,9733 | -16,2333 | -0,5300 | +0,9400 | -2,7125 | 11,1488 | -32,95 | +1,2525 | 6/12 |
| E5d | +0,4633 | -3,9967 | +2,6067 | +2,0633 | +0,2842 | 9,7478 | -23,00 | +4,2492 | 7/12 |
| E7 | +4,9733 | -22,0767 | -0,9533 | -0,5267 | -4,6458 | 13,2704 | -32,94 | -0,6808 | 4/12 |

| Référence non apprenante | V1 (%) | V2 (%) | V3 (%) | V4 (%) | Moyenne (%) |
|---|---:|---:|---:|---:|---:|
| Marché | +4,27 | -15,74 | -2,85 | -1,54 | -3,9650 |
| Buy & Hold | +4,26 | -15,75 | -2,86 | -1,55 | -3,9750 |
| Cash | 0 | 0 | 0 | 0 | 0 |
| Short | -4,28 | +15,73 | +2,84 | +1,53 | +3,9550 |
| Random | +4,3500 | -12,2633 | -9,9200 | -13,4133 | -7,8117 |

Chaque fenêtre a un poids identique ; chaque configuration a trois graines par fenêtre. Les moyennes sont arithmétiques, non des rendements composés. Les références sont dédupliquées par fenêtre et graine (V4 : CSV E7). E5d est la meilleure candidate apprenante parmi les cinq testées : rendement moyen positif, meilleur pire essai et plus faible dispersion globale. Cependant Short dépasse E5d de 3,6708 points en moyenne dans ces périodes majoritairement baissières, et E5d peut perdre 23 %. Les résultats ne démontrent donc pas une supériorité générale du RL, ni une mesure de volatilité du portefeuille. La dispersion porte sur les résultats des essais, pas sur la série de rendements horaires. Les trois fenêtres nouvelles appartenaient aux données d'entraînement des expériences antérieures : la validation rétrospective n'est pas indépendante de la sélection d'hyperparamètres.

**Phase 6 réalisée.** E5d, graine historique 42, a été figée et réentraînée avant le test officiel. Les résultats et les preuves sont détaillés dans le bilan de phase 6 ci-dessous.

Reproduction E2 (identifiants de runs inédits localement) :

```bash
uv run python -m src.prepare_momentum
uv run python -m src.train --algorithm ddqn --feature-set momentum --steps 1200 --seed 42 --device cpu --run-id E2_smoke_seed42
uv run python -m src.train --algorithm ddqn --feature-set momentum --steps 80000 --seed 42 --device cpu --run-id E2_momentum_seed42
uv run python -m src.train --algorithm ddqn --feature-set momentum --steps 80000 --seed 43 --device cpu --run-id E2_momentum_seed43
uv run python -m src.train --algorithm ddqn --feature-set momentum --steps 80000 --seed 44 --device cpu --run-id E2_momentum_seed44
```

Comparaison : [résultats individuels](results/B0_E1_E2_comparison.csv), [statistiques](results/B0_E1_E2_summary.csv), [écarts appariés](results/B0_E1_E2_paired.csv).

Reproduction E3 (exemple E3c ; remplacer le learning rate et le run-id pour les autres variantes et graines) :

```bash
uv run python -m src.train --algorithm ddqn --feature-set base --lr 0.0005 --steps 1200 --seed 42 --device cpu --run-id E3c_smoke_seed42
uv run python -m src.train --algorithm ddqn --feature-set base --lr 0.0005 --steps 80000 --seed 42 --device cpu --run-id E3c_lr_seed42
```

Utiliser des identifiants inédits si les dossiers existent. Fichiers : [résultats individuels](results/B0_E1_E2_E3_comparison.csv), [statistiques](results/B0_E1_E2_E3_summary.csv), [gains](results/E3_gains_vs_E1.csv), [classement](results/E3_ranking.csv).

Reproduction E4 (exemple E4a, adapter la largeur et la graine) :

```bash
uv run python -m src.train --algorithm ddqn --feature-set base --lr 0.0001 --hidden-size 32 --steps 1200 --seed 42 --device cpu --run-id E4a_smoke_seed42
uv run python -m src.train --algorithm ddqn --feature-set base --lr 0.0001 --hidden-size 32 --steps 80000 --seed 42 --device cpu --run-id E4a_arch_seed42
```

Utiliser des identifiants inédits si les dossiers existent. [Résultats individuels](results/B0_E1_E2_E3_E4_comparison.csv), [statistiques](results/B0_E1_E2_E3_E4_summary.csv), [gains](results/E4_gains_vs_E1.csv), [classement](results/E4_ranking.csv).

Reproduction E5 (exemple E5d, adapter les paramètres et la graine) :

```bash
uv run python -m src.train --algorithm ddqn --feature-set base --lr 0.0001 --hidden-size 128 --epsilon-decay-steps 40000 --epsilon-min 0.10 --steps 1200 --seed 42 --device cpu --run-id E5d_smoke_seed42
uv run python -m src.train --algorithm ddqn --feature-set base --lr 0.0001 --hidden-size 128 --epsilon-decay-steps 40000 --epsilon-min 0.10 --steps 80000 --seed 42 --device cpu --run-id E5d_exploration_seed42
```

Utiliser des identifiants inédits si les dossiers existent. [Résultats individuels](results/B0_E1_E2_E3_E4_E5_comparison.csv), [statistiques](results/B0_E1_E2_E3_E4_E5_summary.csv), [gains](results/E5_gains_vs_E1.csv), [classement](results/E5_ranking.csv).

Reproduction E6 (exemple E6a) :

```bash
uv run python -m src.train --algorithm ddqn --feature-set base --lr 0.0001 --hidden-size 128 --epsilon-decay-steps 40000 --epsilon-min 0.05 --turnover-penalty 0.0001 --steps 1200 --seed 42 --device cpu --run-id E6a_smoke_seed42
uv run python -m src.train --algorithm ddqn --feature-set base --lr 0.0001 --hidden-size 128 --epsilon-decay-steps 40000 --epsilon-min 0.05 --turnover-penalty 0.0001 --steps 80000 --seed 42 --device cpu --run-id E6a_reward_seed42
```

Utiliser des identifiants inédits si les dossiers existent. [Résultats individuels](results/B0_E1_E2_E3_E4_E5_E6_comparison.csv), [statistiques](results/B0_E1_E2_E3_E4_E5_E6_summary.csv), [gains](results/E6_gains_vs_E1.csv), [classement](results/E6_ranking.csv), [récompenses d'entraînement](results/E6_training_rewards.csv).

Reproduction E7 (exemple graine 42) :

```bash
uv run python -m src.train --algorithm ddqn --feature-set base --lr 0.0005 --hidden-size 128 --epsilon-decay-steps 40000 --epsilon-min 0.10 --turnover-penalty 0 --steps 1200 --seed 42 --device cpu --run-id E7_smoke_seed42
uv run python -m src.train --algorithm ddqn --feature-set base --lr 0.0005 --hidden-size 128 --epsilon-decay-steps 40000 --epsilon-min 0.10 --turnover-penalty 0 --steps 80000 --seed 42 --device cpu --run-id E7_combination_seed42
```

Utiliser des identifiants inédits si les dossiers existent. [Résultats individuels](results/B0_E1_E2_E3_E4_E5_E6_E7_comparison.csv), [statistiques](results/B0_E1_E2_E3_E4_E5_E6_E7_summary.csv), [gains](results/E7_gains_vs_E1.csv), [classement](results/E7_ranking.csv), [interaction](results/E7_interaction.csv).

Reproduction de la robustesse (exemple V1, E5d, graine 42) :

```bash
uv run python -m src.train --algorithm ddqn --feature-set base --lr 0.0001 --hidden-size 128 --epsilon-decay-steps 40000 --epsilon-min 0.10 --turnover-penalty 0 --window V1 --steps 80000 --seed 42 --device cpu --run-id R_V1_E5d_reproduction_seed42
uv run python -m src.analyze_robustness
```

Utiliser un identifiant inédit pour réentraîner sans écraser les résultats historiques. L'analyse utilise les identifiants historiques publiés. [Évaluations apprenantes](results/R_comparison.csv), [références](results/R_baselines.csv), [statistiques par fenêtre](results/R_by_window.csv), [classement global](results/R_ranking.csv).

## 7. Phase 6 — Évaluation officielle (réalisée)

Figer le modèle et ses paramètres avant d'utiliser le test officiel du 17 août au 17 septembre 2026 (fin exclue). Appeler la fonction `evaluate_agent` du notebook avec l'agent final et l'environnement officiel. L'exemple prévoit 10 épisodes et aucun plafond de pas ; ces épisodes rejouent la même fenêtre de marché. Ne pas sélectionner les hyperparamètres à partir du test.

Fichier de remise attendu : `eval/evaluation_results.csv`, avec l'en-tête exact suivant :

```csv
episode,portfolio_return,market_return,excess_return,steps,total_reward
```

Les rendements sont exprimés sous forme décimale et l'excess return est la différence entre le rendement du portefeuille et celui du marché. Le [CSV final](eval/evaluation_results.csv) a été publié et son contenu vérifié.

### Phase 6 — Modèle figé et évaluation officielle (28 novembre 2026)

**Choix avant le test.** E5d (Double DQN, 7 → 128 → 128 → 5, 18 181 paramètres, ReLU, Adam, MSE, LR 0,0001, gamma 0,99, batch 64, replay 50 000, cible synchronisée toutes les 250 mises à jour, epsilon initial 1, minimum 0,10, décroissance 40 000 après 1 000 interactions, apprentissage toutes les 4 interactions, aucune pénalité additionnelle). Graine historique 42 choisie sans sélectionner la meilleure graine interne 43. Protocole publié avant la mesure officielle (`de8de2b`).

**Réentraînement final (6A–6B).** Réutilisation de la boucle d'apprentissage sur les 8 760 bougies autorisées, du 17 août 2025 au 17 août 2026 exclu. Smoke de 1 200 interactions, 51 mises à jour, 48 tests locaux réussis. Entraînement complet : 80 000 interactions, 19 751 mises à jour, 15,23 secondes dans le journal local, neuf épisodes complets de 8 759 transitions et un épisode partiel de 1 169 transitions, aucune terminaison anticipée, epsilon final 0,10. La récompense cumulée des épisodes complets passe de -1,311799 à -0,560923 avec des fluctuations ; la MSE moyenne passe de 0,000384640 à 0,000035811. Le dixième épisode, plus court, n'est pas comparable. Ni la perte ni la récompense d'apprentissage avec exploration ne démontrent une rentabilité hors échantillon. Cumul du projet : 103 entraînements complets (102 expérimentaux + 1 final), 8 240 000 interactions hors smoke tests.

Le modèle final, sa [configuration](results/final/config.json), son [historique](results/final/training.csv), ses [poids](results/final/dqn.pt) et son [empreinte](results/final/model_sha256.txt) sont publiés au commit `cb1f788`. Taille : 75 429 octets ; paramètres finis et chargement strict validés localement. SHA256 : `a83a1791aa4244b8d1bbe291243dc65f24bf48e8e655af643559ad5e12cec3a6`.

**Préparation de l'évaluateur (6C).** Extraction de `evaluate_agent` du notebook dans `src/teacher_evaluator.py`. Deux variables locales inutilisées `info` renommées `_info` (Ruff RUF059) ; comparaison AST au notebook après annulation des renommages réussie. Le test limité à 20 transitions échouait car TradingEnv n'avait pas encore construit `results_metrics` ; le test a été corrigé pour utiliser deux épisodes complets, sans changer le calcul des rendements ni le protocole officiel. Ruff conforme, 52/52 tests locaux en 2,19 s. Les quatre fichiers de la phase 6C sont publiés au commit `61e0657` avant le lancement officiel.

**Contrôle technique V4.** Dix épisodes complets (743 pas chacun), rendement moyen -14,053 %, marché -1,54 %, excès -12,513 points, pire -15,30 %, meilleur -13,91 %, 0/10 positifs. Aucun changement des poids. [CSV de contrôle](results/final/evaluation_smoke.csv). V4 appartient désormais aux données du réentraînement : il s'agit d'un diagnostic in-sample, pas d'une validation indépendante. La graine 42 et les poids ont été conservés malgré cette dégradation.

**Protocole officiel (6D).** Du 17 août au 17 septembre 2026 exclu, 744 observations horaires, positions [-1, 0, 0.5, 1, 2], frais de transaction 0,01 %, intérêt d'emprunt 0,0003 % par heure. Position initiale aléatoire comme dans le notebook, contrairement à Cash fixe pendant les expériences internes. Graine d'évaluation 42 fixée avant le test ; politique greedy, 10 épisodes sans plafond de pas, aucun apprentissage. `env.unwrapped` expose la méthode `get_metrics` attendue par le notebook. Pas de modification de la fonction de calcul des métriques. Le script vérifie la configuration, l'empreinte, les poids inchangés, les colonnes, les valeurs finies et l'excès de rendement, et refuse d'écraser un CSV existant.

#### Résultats officiels obtenus et publiés

| Épisode | Portefeuille (%) | Marché (%) | Excès (points) | Transitions |
|---:|---:|---:|---:|---:|
| 1 | +9,09 | +21,12 | -12,03 | 743 |
| 2 | +9,08 | +21,12 | -12,04 | 743 |
| 3 | +9,10 | +21,12 | -12,02 | 743 |
| 4 | +9,08 | +21,12 | -12,04 | 743 |
| 5 | +9,08 | +21,12 | -12,04 | 743 |
| 6 | +7,46 | +21,12 | -13,66 | 743 |
| 7 | +9,10 | +21,12 | -12,02 | 743 |
| 8 | +9,10 | +21,12 | -12,02 | 743 |
| 9 | +9,10 | +21,12 | -12,02 | 743 |
| 10 | +9,08 | +21,12 | -12,04 | 743 |
| Moyenne | +8,927 | +21,120 | -12,193 | 743 |

Statistiques recalculées indépendamment à partir des dix lignes du [CSV officiel publié](eval/evaluation_results.csv) : médiane +9,085 %, écart-type échantillonnal 0,515537 point, min +7,46 %, max +9,10 %, 10/10 positifs, 0/10 au-dessus du marché, 7 430 transitions, aucun épisode écourté, récompense cumulée moyenne 0,085520. Les six colonnes et dix lignes correspondent exactement au journal local. CSV publié au commit `eb7836f` ; 551 octets en local (CRLF), 540 octets dans Git (LF), même contenu après normalisation. SHA256 du CSV local Windows : `1b7dc4a64b162ec235923330f982de6dee62fcb9ea4c2fbff6ab90edbdb4d17e` (dépend des fins de ligne). L'empreinte SHA256 du modèle a été contrôlée localement après évaluation ; le blob Git des poids est inchangé depuis `cb1f788` (75 429 octets). Le dernier contrôle local valide 52 tests en 2,17 s et Ruff sans erreur. Les résultats ont été vérifiés à partir des CSV et des journaux, sans réexécuter l'évaluation à distance.

**Conclusion.** Sur les quatre fenêtres internes, E5d améliore B0 de 11,5517 points et le marché de 4,2492 points en moyenne, mais reste en retrait de Short. Le réentraînement complet ne reproduit pas la performance de V4, et le test officiel est positif en absolu mais sous-performe le marché de 12,193 points. Les conditions d'entraînement et d'initialisation diffèrent : ces comparaisons ne sont pas toutes contrôlées. Les dix épisodes officiels rejouent les mêmes prix ; leur dispersion n'est pas une estimation de risque horaire ni une preuve de généralisation. La politique exacte et ses causes de sous-performance ne sont pas établies par les seuls six champs du CSV. Aucun résultat officiel comparable de B0 n'a été mesuré ; ne pas attribuer à l'optimisation une amélioration démontrée sur le test officiel. Conserver les résultats sans ajuster le modèle après le test.

**Reproduction.** Avec les données préparées et les dépendances verrouillées, `uv run python -m pytest -q` et `uv run ruff check src tests` vérifient le code. `uv run python -m src.evaluate_final --official` permet de reproduire le protocole avec les poids publiés, dans un environnement de reproduction distinct où le CSV de destination n'existe pas. Ne pas supprimer ou écraser le livrable original. `uv run python -m src.train_final` reproduit la procédure d'entraînement dans un espace sans exécution existante, sans garantie d'identité binaire sur une autre plateforme. Le modèle officiel est celui dont l'empreinte figure ci-dessus.

## Phase 6E — Diagnostic approfondi du modèle figé (28 novembre 2026)

**Statut : diagnostics et analyse des coûts V4 et officielle réalisés et publiés ; reproductibilité alors à vérifier (validée depuis en 6E.6).** Branche `phase-6e-deep-analysis` issue du commit officiel `10ce550`. Le modèle E5d, sa configuration, les poids et le CSV officiel restent inchangés. Les scripts `src/analyze_final.py`, `src/plot_experiments.py` et `tests/test_analysis.py` sont publiés au jalon `6ee3ac6` ; formatage local réussi, Ruff conforme, 58 tests réussis en 2,27 s au dernier contrôle (52 historiques + 6 nouveaux). Aucun nouvel entraînement ; cumul inchangé de 103 entraînements et 8 240 000 interactions hors smoke tests.

La reproduction V4 correspond au CSV du contrôle technique initial, avec dix épisodes complets de 743 décisions, soit 7 430 décisions et 7 440 observations de trajectoire vérifiées localement (reset inclus). Les contrôles du script confirment les poids et le CSV source inchangés. Cinq CSV et 14 PNG V4 sont publiés au commit `5edf754` : dix graphiques expérimentaux et quatre graphiques V4. Le diagnostic officiel est publié au commit `0b96f40`.

| Indicateur (moyenne des 10 épisodes) | DDQN final | Marché |
|---|---:|---:|
| Rendement cumulé non arrondi par épisode, moyenne (%) | -14,0527 | -1,5434 |
| Maximum Drawdown (%) | 14,6178 | 6,4517 |
| Volatilité horaire (%) | 0,36105 | 0,27111 |
| Sharpe horaire (rf=0) | -0,05464 | -0,00637 |
| Sortino horaire (rf=0) | -0,07120 | -0,00892 |

Moyennes recalculées depuis les CSV de synthèse publiés sur GitHub. Les rendements du CSV enseignant sont arrondis à deux décimales de pourcentage par épisode. V4 est incluse dans le réentraînement final ; diagnostic rétrospectif in-sample, pas une validation indépendante. Dix épisodes sur les mêmes prix, pas dix marchés indépendants.

| Position cible | Décisions | Fréquence (%) |
|---|---:|---:|
| Short -100 % | 4 449 | 59,8789 |
| Cash | 0 | 0 |
| Long +50 % | 0 | 0 |
| Long +100 % | 1 800 | 24,2261 |
| Long +200 % | 1 181 | 15,8950 |

L'agent change de position 5 661 fois sur 7 430 décisions (76,1911 %, 566,1 par épisode, transition initiale comprise). Position cible moyenne -3,8627 %, exposition réelle nette moyenne au début de l'heure -4,0085 %, exposition réelle absolue moyenne 115,8421 %. Somme moyenne des variations absolues de position cible : 1 335,5 (unités de ratio de position). Ce proxy n'est ni le turnover monétaire ni un montant de frais. Drawdown environ 2,27 fois celui du marché et volatilité environ 33 % supérieure. L'agent n'utilise jamais Cash ni Long +50 % sur V4 ; l'exposition nette proche de zéro masque de fortes expositions opposées. Les coûts et mauvais choix directionnels sont des hypothèses à investiguer, pas des causes démontrées. Les fréquences des dix épisodes ne constituent pas des observations indépendantes.

### Diagnostic comparatif publié — V4 et période officielle

Les scripts formatés et le diagnostic V4 sont publiés au commit `5edf754` ; le diagnostic officiel au commit `0b96f40`. Dernier contrôle local : Ruff conforme, 58 tests réussis en 2,27 s. 10 CSV et 18 PNG publiés (10 graphiques expérimentaux, 4 V4, 4 officiels), 14 860 décisions et 14 880 observations de trajectoire (resets inclus) sur 20 épisodes. Les deux évaluations d'origine ont été reproduites, les poids et le CSV officiel sont inchangés. Les statistiques des petits CSV de synthèse ont été recalculées indépendamment sur GitHub ; le CSV officiel reproduit est textuellement identique au CSV de remise. Les tailles et chemins des grands historiques et des figures sont contrôlés via Git ; les trajectoires intégrales et les images binaires n'ont pas été réexécutées ou inspectées indépendamment à distance.

| Indicateur (moyenne par épisode) | DDQN V4 | Marché V4 | DDQN officiel | Marché officiel |
|---|---:|---:|---:|---:|
| Rendement CSV enseignant (%) | -14,053 | -1,54 | +8,927 | +21,12 |
| Rendement non arrondi (%) | -14,052728 | -1,543374 | +8,929440 | +21,120454 |
| Maximum Drawdown (%) | 14,617851 | 6,451723 | 14,694745 | 7,707820 |
| Volatilité horaire (%) | 0,361048 | 0,271112 | 0,649798 | 0,448260 |
| Sharpe horaire, rf=0 | -0,054641 | -0,006368 | 0,020895 | 0,059765 |
| Sortino horaire, rf=0 | -0,071201 | -0,008916 | 0,038535 | 0,100990 |

Les différences entre rendements arrondis et non arrondis proviennent de l'arrondi des métriques du notebook, pas d'une modification du modèle. Ratios horaires non annualisés. Les 10 épisodes d'une période rejouent les mêmes prix ; V4 est désormais in-sample. Sur les deux périodes, le DDQN présente davantage de drawdown et de volatilité que le marché, et de moins bons ratios ajustés du risque. Sur la période officielle, drawdown environ 1,91 fois supérieur, volatilité environ 45 % supérieure, sous-performance officielle -12,193 points malgré un rendement positif.

| Position cible | V4 (nombre) | Officielle (nombre) | Officielle (%) |
|---|---:|---:|---:|
| Short -100 % | 4 449 | 4 950 | 66,621803 |
| Cash | 0 | 0 | 0 |
| Long +50 % | 0 | 0 | 0 |
| Long +100 % | 1 800 | 1 640 | 22,072678 |
| Long +200 % | 1 181 | 840 | 11,305518 |

| Comportement | V4 | Officielle |
|---|---:|---:|
| Changements par épisode | 566,1 | 474,9 |
| Fréquence des changements (%) | 76,191117 | 63,916555 |
| Exposition cible nette moyenne (%) | -3,862719 | -21,938089 |
| Exposition réelle nette moyenne (%) | -4,008483 | -21,900177 |
| Exposition réelle absolue moyenne (%) | 115,842107 | 111,458439 |
| Somme moyenne des variations absolues de position cible | 1 335,5 | 1 093,9 |

Les variations de position cible ne mesurent pas le volume monétaire. L'agent n'utilise ni Cash ni Long +50 %, avec une préférence pour le Short même sur un marché globalement haussier. Cela motive l'analyse des coûts et du comportement directionnel sans en démontrer la causalité. Les comptes d'actions sont identiques entre les dix épisodes officiels ; l'identité des séquences complètes n'est pas déduite des seuls comptes.

**Résultats et graphiques :** [diagnostic V4](results/analysis/V4/), [diagnostic officiel](results/analysis/official/), [graphiques expérimentaux](figures/experiments/), [graphiques V4](figures/V4/), [graphiques officiels](figures/official/). Le CSV officiel de remise, la configuration et les poids restent ceux de `10ce550`. Les travaux ultérieurs sont des diagnostics ou des expériences exploratoires post-test, non une nouvelle sélection officielle.

### Phase 6E.5 — Inspection des coûts (historique de préparation, 28 novembre)

Le journal du 28 novembre confirme l'inspection du code installé de Gym Trading Env 0.3.5. Le portefeuille initial vaut 1 000 unités de devise. `TradingEnv._take_action` ne déclenche une transaction que si la position cible change. La transaction intervient au prix courant, puis l'environnement avance d'une heure, traite les éventuels ordres limites (non utilisés par notre agent), met à jour les intérêts et valorise le portefeuille. `Portfolio.valorisation(p)` vaut `(asset - interest_asset) * p + fiat - interest_fiat`. Les actifs et la monnaie peuvent être négatifs pour représenter les emprunts.

- Frais : taux 0,0001 (0,01 %). `trade_to_position` règle éventuellement une fraction des intérêts avant de calculer la quantité échangée, applique une correction de quantité selon le sens du trade, puis prélève la commission en actif à l'achat ou en devise à la vente. La perte de valorisation juste avant/après la transaction au même prix permet de mesurer les frais ; le notionnel brut doit être calculé sur la quantité échangée avant commission, distincte des remboursements d'intérêts.
- Intérêts : taux 0,000003 par heure (0,0003 %). `update_interest` affecte (et n'additionne pas) `max(0, -asset) * taux` et `max(0, -fiat) * taux` aux deux passifs d'intérêts. Attention : cette sémantique de la version installée n'est pas une accumulation conventionnelle de tous les intérêts horaires. Distinguer passifs renouvelés, remboursements effectivement réalisés, variation nette de passifs et valorisation au prix courant ; ne pas sommer naïvement les passifs comme des frais payés.
- Prochaine implémentation : instrumenter les opérations réelles du portefeuille sans modifier ses règles. Pour chaque heure, mesurer la commission par différence de valorisation au prix de transaction, puis le P&L de détention avec les quantités nettes après transaction au changement de prix, enfin l'effet de la mise à jour des intérêts au nouveau prix. Réconcilier ces composantes avec la variation exacte de valorisation, avec tolérance numérique. Le turnover sera défini comme le notionnel brut échangé rapporté à la valorisation avant trade (somme par épisode), en distinguant remboursements et trades. Tester achat, vente, short, levier, absence de transaction, réduction de dette, mise à jour répétée et cas de frais nuls.
- Prévoir `src/analyze_costs.py`, `tests/test_costs.py`, historiques de transactions, réconciliation et graphiques dans un dossier séparé. Vérifier d'abord V4 puis rejouer seulement le modèle officiel figé ; ne pas modifier le modèle, l'évaluateur ou le CSV de remise. Aucune mesure chiffrée des frais/turnover exacts n'est encore disponible. Ne pas attribuer la sous-performance aux seuls coûts avant réconciliation.

### Phase 6E.5 — Coûts et turnover : analyse réalisée et publiée (29 novembre 2026)

Reconstruction déterministe des opérations de `TargetPortfolio` (Gym Trading Env 0.3.5), à partir des trajectoires déjà publiées, sans réentraîner ni relancer l'agent. `src/analyze_costs.py` mesure la commission au prix d'exécution, le notionnel brut hors remboursement, le P&L de détention et l'effet de la mise à jour des passifs ; `tests/test_costs.py` couvre sept cas (achats, ventes, short, levier, détention, frais nuls, remplacement et remboursement des intérêts). Chaque transition vérifie valorisation, position réelle et récompense historique. Identité comptable : variation de valeur = P&L de détention - commissions + effet net des intérêts. Contrôles locaux : 14 860 transitions, 20 épisodes, 10 410 changements, erreur de réconciliation affichée nulle. Poids, configuration et CSV de remise inchangés. Dernier contrôle Ruff conforme, 65 tests réussis en 2,28 s.

| Moyenne par épisode (USDT simulés, sauf indication) | V4 | Officielle |
|---|---:|---:|
| Capital initial | 1000 | 1000 |
| Capital final | 859,472722 | 1089,294398 |
| Rendement non arrondi (%) | -14,052728 | +8,929440 |
| Commissions | 126,478217 | 121,165131 |
| Commissions / capital initial (%) | 12,647822 | 12,116513 |
| Notionnel brut cumulé | 1264782,169141 | 1211651,305972 |
| Turnover cumulé (sans unité) | 1335,441337 | 1093,712632 |
| Intérêts remboursés mesurés | 0 | 0 |
| Effet net des intérêts | -0,002518494 | -0,003124112 |
| P&L de détention | -14,046542 | +210,462653 |
| P&L net | -140,527278 | +89,294398 |
| Changements de position | 566,1 | 474,9 |
| Erreur maximale de réconciliation | 0 | 0 |

Statistiques recalculées sur les deux CSV de synthèse distants (10 lignes chacun). Les deux grands historiques et quatre PNG sont présents ; leurs tailles sont vérifiées, pas leur contenu binaire intégral à distance. Les commissions représentent 90,0 % de la perte nette V4, 57,57 % des gains de détention officiels et environ 99,39 % de l'écart comptable au marché officiel non arrondi (+21,120454 %). Le turnover diminue de 18,1 % entre les périodes mais reste élevé. Le P&L de détention est calculé sur la trajectoire réellement soumise aux coûts ; ce n'est pas un scénario sans frais ni une démonstration causale. Les intérêts nuls remboursés ne signifient pas absence d'emprunt ; la bibliothèque remplace les passifs. Le CSV enseignant conserve +8,927 %, marché +21,12 %, écart -12,193 points. V4 est in-sample pour le modèle final ; dix épisodes d'une période ne sont pas dix marchés indépendants.

Publication : V4 `adfd75b` (quatre fichiers), officiel et graphiques `f39020e` (sept fichiers). Incident : le script graphique n'avait pas été créé lors du premier essai (os error 2 / No module named src.plot_costs) ; création, formatage, génération des quatre PNG puis publication réussis. Les 480 fichiers historiques sont inchangés avant la mise à jour documentaire. Les graphiques transmis ont été examinés visuellement ; le sixième épisode est moins performant dans les deux périodes, les commissions progressent presque continuellement. Les axes des graphiques par épisode diffèrent entre périodes, et les intérêts nets très faibles ne sont pas affichés séparément dans ce graphique ; la cascade les inclut.

**Livrables :** [coûts V4](results/cost_analysis/V4/), [coûts officiels](results/cost_analysis/official/), [quatre graphiques](figures/cost_analysis/). Total : 14 CSV de diagnostic et 22 PNG, 65 tests, 103 entraînements et 8 240 000 interactions hors smoke tests.

**Jalon historique — 6E.6 (terminé depuis) :** installation propre avec dépendances verrouillées et données préparées, contrôle des 65 tests, reproduction du CSV figé dans un espace distinct sans écraser le livrable. Vérifier la procédure de préparation des données et signaler toute dépendance réseau ou plateforme. Ensuite E8 PER, E9 gamma, E10 positions, E11 replay/cible, E12 features, E13 entraînement et autres algorithmes : travaux exploratoires, sans nouvelle sélection sur la période officielle. Les diagnostics motivent aussi une étude ciblée de la maîtrise des coûts, sans garantir qu'une pénalité ou PER améliore les rendements. Soutenance et remise restent à préparer.

## 8. Phase 7 — Soutenance et remise (prévue)

Présenter la problématique, les données, le choix de DQN, les premiers résultats, les hypothèses d'optimisation, les comparaisons et les limites. Préparer une version reproductible du code et le CSV final, puis respecter la limite de dix minutes.

## 9. Structure versionnée actuelle

```text
.
├── README.md
├── CONTEXT.md
├── AVANCEMENT.md
├── .gitignore
├── .python-version
├── pyproject.toml
├── uv.lock
├── src/
│   ├── analyze_costs.py
│   ├── plot_costs.py
│   ├── analyze_final.py
│   ├── plot_experiments.py
│   ├── evaluate_final.py
│   ├── teacher_evaluator.py
│   ├── train_final.py
│   ├── analyze_robustness.py
│   ├── prepare_data.py
│   ├── prepare_momentum.py
│   ├── split_data.py
│   ├── trading_env.py
│   ├── train.py
│   ├── validation.py
│   └── agents/
│       ├── baselines.py
│       └── dqn.py
├── results/
│   ├── final/ (config.json, training.csv, dqn.pt, model_sha256.txt, evaluation_smoke.csv)
│   ├── final_smoke_seed42/
│   ├── R_V{1,2,3}_{B0,E1,E3c,E5d,E7}_seed{42,43,44}/
│   ├── R_V{1,2,3}_smoke_seed42/
│   ├── R_V4_control_smoke_seed42/
│   ├── R_comparison.csv
│   ├── R_baselines.csv
│   ├── R_by_window.csv
│   ├── R_ranking.csv
│   ├── B0_cpu_seed42/
│   ├── B0_cpu_seed43/
│   ├── B0_cpu_seed44/
│   ├── E7_combination_seed{42,43,44}/
│   ├── E7_smoke_seed42/
│   ├── B0_E1_E2_E3_E4_E5_E6_E7_comparison.csv
│   ├── B0_E1_E2_E3_E4_E5_E6_E7_summary.csv
│   ├── E7_gains_vs_E1.csv
│   ├── E7_ranking.csv
│   ├── E7_interaction.csv
│   ├── E6_control_smoke_seed42/
│   ├── E6{a,b,c,d}_reward_seed{42,43,44}/
│   ├── E6{a,b,c,d}_smoke_seed42/
│   ├── B0_E1_E2_E3_E4_E5_E6_comparison.csv
│   ├── B0_E1_E2_E3_E4_E5_E6_summary.csv
│   ├── E6_gains_vs_E1.csv
│   ├── E6_ranking.csv
│   ├── E6_training_rewards.csv
│   ├── E5{a,b,c,d}_exploration_seed{42,43,44}/
│   ├── E5{a,b,c,d}_smoke_seed42/
│   ├── B0_E1_E2_E3_E4_E5_comparison.csv
│   ├── B0_E1_E2_E3_E4_E5_summary.csv
│   ├── E5_gains_vs_E1.csv
│   ├── E5_ranking.csv
│   ├── E4{a,b,c}_arch_seed{42,43,44}/
│   ├── E4{a,b,c}_smoke_seed42/
│   ├── B0_E1_E2_E3_E4_comparison.csv
│   ├── B0_E1_E2_E3_E4_summary.csv
│   ├── E4_gains_vs_E1.csv
│   ├── E4_ranking.csv
│   ├── E3{a,b,c,d}_lr_seed{42,43,44}/
│   ├── E3{a,b,c,d}_smoke_seed42/
│   ├── B0_E1_E2_E3_comparison.csv
│   ├── B0_E1_E2_E3_summary.csv
│   ├── E3_gains_vs_E1.csv
│   ├── E3_ranking.csv
│   ├── E2_momentum_seed42/
│   ├── E2_momentum_seed43/
│   ├── E2_momentum_seed44/
│   ├── E2_smoke_seed42/
│   ├── B0_E1_E2_comparison.csv
│   ├── B0_E1_E2_summary.csv
│   ├── B0_E1_E2_paired.csv
│   ├── E1_ddqn_seed42/
│   ├── E1_ddqn_seed43/
│   ├── E1_ddqn_seed44/
│   ├── E1_smoke_seed42/
│   ├── B0_E1_comparison.csv
│   ├── B0_E1_summary.csv
│   ├── B0_E1_paired.csv
│   └── B0_smoke_seed42/
│       ├── config.json
│       ├── training.csv
│       └── validation.csv
└── tests/
    ├── test_architecture.py
    ├── test_data.py
    ├── test_dqn.py
    ├── test_double_dqn.py
    ├── test_exploration.py
    ├── test_reward.py
    ├── test_momentum.py
    ├── test_trading_env.py
    ├── test_windows.py
    ├── test_final.py
    ├── test_final_evaluation.py
    ├── test_analysis.py
    └── test_costs.py
```

Les dossiers de données et de modèles sont générés localement. Les notebooks de référence de l'enseignant ne sont pas inclus. Ne versionner ni les environnements virtuels ni les secrets.

## 10. Suivi des phases

| Phase | État |
|---|---|
| 1. Analyse et cadrage | Terminée sur le plan documentaire ; choix expérimentaux à confirmer en binôme |
| 2. Environnement et données | Terminée, tests validés |
| 3. Implémentation DQN | Validée, smoke test publié |
| 4. Entraînement | Terminée, résultats B0 publiés et vérifiés |
| 5. Optimisation | E1 à E7 et robustesse publiées |
| 6. Évaluation officielle | Réalisée et publiée (`eb7836f`) |
| 6E. Analyse approfondie | Diagnostics et coûts V4 et officiels publiés ; reproductibilité validée |
| 7. Soutenance et remise | À faire |
| 8. Extensions DDQN | E8, E9 et E10 terminées ; E11–E13 à réaliser |
| 9. Autres algorithmes | Extensions exploratoires à réaliser |

Actualiser ce README avec les commandes vérifiées, les configurations effectives et les résultats au fur et à mesure. Consigner les preuves et décisions dans [AVANCEMENT.md](AVANCEMENT.md).

## Références

- Notebook officiel : `Project_Instruction_New_Class.ipynb`.
- Cours et corrigé TD3 (DQN et Double DQN).
- [Documentation Gym Trading Env](https://gym-trading-env.readthedocs.io/en/latest/).
- [API Binance — Klines](https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints#klinecandlestick-data).

## Phase 6E.6 — Reproductibilité sur clone indépendant (29 novembre 2026)

Validation locale à partir de `a321899` : clone neuf, environnement virtuel neuf, `uv sync --locked` réussi (134 paquets installés), Python 3.12.16, PyTorch 2.9.1+cu128, NumPy 2.2.6, pandas 2.3.3, Gymnasium 1.2.1, Gym Trading Env 0.3.5, Matplotlib 3.10.7, pytest 9.2.0 et Ruff 0.17.6. L'avertissement de hardlink de uv a entraîné une copie des fichiers, sans échec d'installation. Le fichier brut de confiance a été copié, les scripts de préparation/split/momentum ont été réexécutés ; égalité exacte des six DataFrames (8760×11, 744×11, 8016×11, 744×11, 8016×14, 744×14). Ruff conforme, 65 tests en 11,86 s. Le CSV de référence a été préservé dans le clone ; l'évaluation officielle du modèle figé a reproduit ses dix lignes et six colonnes (atol=1e-12, rtol=1e-9), +8,927 % vs +21,12 %, excès -12,193 points, 743 transitions par épisode. SHA256 des poids conforme. Aucun réentraînement, téléchargement neuf des données ni validation multiplateforme ; ne pas pousser depuis le clone de reproduction.

## E8 — Historique de l'implémentation initiale du PER

Branche `phase-8-prioritized-replay`, commit `4dc1bd7` : nouveau `src/agents/per.py`, `tests/test_per.py`, options de `src/train.py` réservées au DDQN exploratoire. Le chemin uniforme historique et le modèle de remise sont inchangés. PER proportionnel avec arbres somme/minimum, tirages indépendants avec remise, priorité brute |TD|+1e-6, insertion au maximum historique, mises à jour des indices répétés par maximum, pondération IS normalisée par le maximum global, beta linéaire de 0,4 à 1 sur les mises à jour planifiées. MSE pondérée et cible Double DQN inchangée. Alpha nul est uniforme **avec remise**, et non identique au ReplayBuffer historique sans remise. Sept cas de tests nouveaux prévus (72 tests attendus). À ce jalon historique, aucun test ni entraînement E8 n'avait encore été exécuté.

Protocole : E5d contrôle (lr=1e-4, largeur 128, gamma=0,99, epsilon min 0,10, décroissance 40000, pénalité nulle, 80000 interactions, CPU), variantes E8a/b/c alpha 0,3/0,6/1. Contrôle supplémentaire E8u alpha=0, pour distinguer l'effet de l'échantillonnage avec remise. Smoke tests V4, puis trois graines 42/43/44 par variante sur V4 et comparaison avec E5d historique ; extension aux fenêtres V1–V3 après validation des résultats. Beta évolue sur les mises à jour (19751 pour 80000 interactions). Aucune consultation du test officiel pour la sélection ; comparaisons rétrospectives exclusivement internes. Les résultats historiques et les poids/CSV de remise restent figés. Mesures de risque et coût des nouveaux agents à instrumenter avant comparaison finale.

## E8 — Résultats V4 validés et publiés (v2.11)

**Date :** 29 novembre 2026.
**Commit expérimental :** `921b2a5`.
**Branche :** `phase-8-prioritized-replay`.

### Validation technique

- 72 tests unitaires réussis, Ruff conforme.
- 4 smoke tests réussis.
- 12 entraînements complets de 80 000 interactions.
- 19 751 mises à jour par entraînement.
- 743 transitions de validation par agent.
- 57 fichiers publiés et contrôlés.
- 12 configurations distantes vérifiées.

### Résultats sur V4

| Configuration | Alpha | Moyenne (%) | Écart-type (pts) | Gain vs E5d (pts) | Changements moyens |
|---|---:|---:|---:|---:|---:|
| E5d | - | 2,0633 | 4,6140 | 0 | 53,67 |
| E8a | 0,3 | -0,6467 | 3,9127 | -2,7100 | 305,33 |
| E8c | 1,0 | -2,1733 | 3,2486 | -4,2367 | 174,67 |
| E8b | 0,6 | -2,7367 | 1,1951 | -4,8000 | 50,00 |
| E8u | 0 | -7,9567 | 9,7768 | -10,0200 | 152,67 |

### Conclusion scientifique

Aucune variante PER ne dépasse E5d en rendement
moyen sur V4. E8a est la meilleure variante PER.
E8b réduit la dispersion entre graines et légèrement
les changements de position, mais reste déficitaire.

Les variantes avec priorisation dépassent E8u en
moyenne, sans démontrer une supériorité sur E5d.

La dispersion entre graines ne mesure pas la
volatilité financière. Les changements de position
ne mesurent pas directement les commissions.

Les pertes MSE pondérées et non pondérées ne sont
pas directement comparables.

### Avancement cumulé

- 23 configurations expérimentales.
- 115 entraînements complets.
- 9 200 000 interactions hors smoke tests.
- 72 tests unitaires réussis.
- 25 graphiques.

### Résultats et visualisations

- [Comparaison](results/E8_comparison.csv)
- [Synthèse](results/E8_summary.csv)
- [Gains appariés](results/E8_gains_vs_E5d.csv)
- [Graphiques](figures/per/)

### Prochaine étape prévue à ce jalon historique

Réaliser 36 entraînements complémentaires sur
V1, V2 et V3 avec E8u, E8a, E8b et E8c,
graines 42, 43 et 44.

Comparer aux résultats historiques E5d, puis
instrumenter les risques et les coûts réels.

Le modèle officiel E5d et le CSV de remise restent
figés. Ces expériences sont exploratoires et ne
doivent pas utiliser la période officielle pour
sélectionner une nouvelle configuration.

## E8 — Bilan scientifique final (v2.12)

**Date :** 29 novembre 2026.

### Protocole et validation

- Double DQN, replay PER, alpha 0 / 0,3 / 0,6 / 1.
- Quatre fenêtres internes V1, V2, V3 et V4.
- Trois graines : 42, 43 et 44.
- 48 entraînements PER de 80 000 interactions.
- 12 entraînements historiques E5d comme référence.
- 60 modèles rechargés et validations reproduites.
- 43 860 transitions rapprochées comptablement.
- 72 tests unitaires réussis, Ruff conforme.
- Aucun réentraînement pendant les diagnostics.
- Poids et CSV protégés inchangés.

### Résultats financiers globaux

Moyennes sur 12 validations par configuration.

| Agent | Rendement exact (%) | Drawdown (%) | Volatilité horaire (%) | Commissions (USDT) | Turnover |
|---|---:|---:|---:|---:|---:|
| E5d | 0,2849 | 10,9383 | 0,3721 | 12,8361 | 141,7608 |
| E8u | -4,8601 | 15,0869 | 0,4410 | 24,5063 | 256,0410 |
| E8a | -5,5845 | 14,3342 | 0,4399 | 53,1559 | 559,3681 |
| E8b | -7,0127 | 13,3547 | 0,3737 | 29,4887 | 305,9323 |
| E8c | -6,1219 | 14,8406 | 0,4682 | 9,3832 | 100,2843 |

### Décomposition comptable du P&L

| Agent | Détention | Commissions | Intérêts nets | P&L net |
|---|---:|---:|---:|---:|
| E5d | 15,7225 | -12,8361 | -0,0375 | 2,8489 |
| E8u | -24,0798 | -24,5063 | -0,0151 | -48,6012 |
| E8a | -2,6867 | -53,1559 | -0,0021 | -55,8447 |
| E8b | -40,5822 | -29,4887 | -0,0564 | -70,1273 |
| E8c | -51,8249 | -9,3832 | -0,0107 | -61,2189 |

Montants moyens en USDT par validation.

### Conclusion scientifique

Aucune variante PER ne dépasse E5d en rendement
moyen sur aucune des quatre fenêtres internes.

E5d conserve les meilleurs rendement moyen,
drawdown moyen, volatilité horaire moyenne,
Sharpe et Sortino moyens.

E8a génère environ 4,14 fois les commissions
de E5d. E8c réduit les commissions de 26,9 %,
mais présente des pertes de détention importantes.

Toutes les variantes E8 présentent une exposition
cible moyenne positive, contrairement à E5d.

Les résultats ne démontrent pas une infériorité
universelle du PER. Ils sont limités au protocole,
aux données et aux graines étudiées.

La décomposition comptable n'est pas une
simulation contrefactuelle sans frais.

Décision : ne pas retenir le PER comme nouvelle
référence. Conserver E5d et le modèle officiel figé.

### Résultats reproductibles

- [Robustesse temporelle](results/per_robustness/)
- [Diagnostics financiers](results/per_diagnostics/)
- [Graphiques de robustesse](figures/per_robustness/)
- [Graphiques financiers](figures/per_diagnostics/)

### Avancement cumulé

- 23 configurations expérimentales.
- 151 entraînements complets.
- 12 080 000 interactions d'apprentissage.
- 72 tests unitaires réussis.
- 40 graphiques.
- E8 : expérimentation et diagnostics terminés.
- Prochaine expérience : E9, discount factor Gamma.

Le modèle officiel E5d et le CSV de remise restent
figés. Aucun choix de configuration complémentaire
ne repose sur la période officielle de test.

### Complément de synthèse E8 — v2.12.1

Les jalons antérieurs sont conservés à titre historique.
Le bilan E8 v2.12 et ce complément constituent
l'état expérimental actuel.

#### Rendements nets moyens par fenêtre (%)

Rendements issus des valorisations exactes des portefeuilles.

| Agent | V1 | V2 | V3 | V4 |
|---|---:|---:|---:|---:|
| E5d | 0,4614 | -3,9957 | 2,6064 | 2,0673 |
| E8u | -0,9979 | -8,9507 | -1,5350 | -7,9568 |
| E8a | -2,0279 | -14,5634 | -5,1003 | -0,6463 |
| E8b | -0,7039 | -17,3260 | -7,2829 | -2,7382 |
| E8c | -3,1530 | -13,1120 | -6,0504 | -2,1722 |

#### Performances ajustées du risque

| Agent | Sharpe horaire | Sortino horaire |
|---|---:|---:|
| E5d | 0,002348 | 0,004452 |
| E8u | -0,014368 | -0,018538 |
| E8a | -0,012793 | -0,016262 |
| E8b | -0,022952 | -0,028161 |
| E8c | -0,015282 | -0,021178 |

Ratios horaires non annualisés, taux sans risque nul.
Les moyennes sont calculées entre validations.

#### Distribution des actions (%)

| Agent | Short | Cash | Long 0,5 | Long 1 | Long 2 |
|---|---:|---:|---:|---:|---:|
| E5d | 49,13 | 7,46 | 21,63 | 9,96 | 11,82 |
| E8u | 22,44 | 7,64 | 7,91 | 40,65 | 21,36 |
| E8a | 17,61 | 16,35 | 23,50 | 10,98 | 31,57 |
| E8b | 26,32 | 22,96 | 18,33 | 19,48 | 12,91 |
| E8c | 24,69 | 11,83 | 21,20 | 12,73 | 29,54 |

Distribution calculée sur 8 772 décisions par configuration.
Les pourcentages sont arrondis.

#### Reproductibilité des analyses E8

Commandes de reproduction :

- `uv run python -m src.analyze_per`
- `uv run python -m src.analyze_per_robustness`
- `uv run python -m src.analyze_per_diagnostics`
- `uv run python -m src.plot_per_diagnostics`
- `uv run ruff check src tests`
- `uv run python -m pytest -q`

Les scripts refusent d'écraser les résultats existants.
Les exécuter dans un espace de reproduction distinct,
sans les fichiers de sortie déjà générés.

Les diagnostics nécessitent les 60 modèles expérimentaux
sauvegardés localement dans models/ et les données préparées.
Les poids intermédiaires ne sont pas versionnés.
La reproduction des diagnostics sur clone neuf nécessite
donc leur transfert ou leur réentraînement.

#### État scientifique actuel

- E8 entièrement exécutée et publiée au commit dbec037.
- 23 configurations expérimentales.
- 151 entraînements complets hors smoke tests.
- 12 080 000 interactions d'apprentissage.
- 72 tests réussis et Ruff conforme.
- 40 graphiques versionnés.
- 43 860 transitions financières rapprochées.
- E5d reste la référence expérimentale.
- Modèle officiel, configuration et CSV inchangés.
- Prochain jalon : E9, étude du facteur Gamma.
- E9 à E13 et phase 9 restent exploratoires.
- Soutenance et remise restent à préparer.

Les quatre fenêtres internes ne constituent pas quatre
tests indépendants. Les conclusions restent descriptives
et limitées aux données et graines étudiées.

## E9 — Résultats intermédiaires V4 (v2.12.2)

**Date :** 29 novembre 2026.

### Implémentation

- Argument --gamma ajouté dans src/train.py.
- Valeur historique par défaut : 0,99.
- Protection du mode d'entraînement final.
- 15 nouveaux tests, soit 87 tests réussis.
- Quatre smoke tests validés.
- Implémentation publiée au commit 37fa58b.
- Replay uniforme historique sans remise.
- Seul Gamma varie entre les configurations comparables.

### Protocole V4

- Quatre nouvelles configurations : E9a, E9b, E9c, E9d.
- Trois graines : 42, 43 et 44.
- 12 nouveaux entraînements de 80 000 interactions.
- Trois entraînements historiques E5d comme contrôle.
- 19 751 mises à jour par entraînement.
- 743 transitions par validation.
- Architecture 7-128-128-5, CPU.
- 15 modèles contrôlés.

### Résultats V4

Rendements en pourcentage et écarts-types en points.

| Agent | Gamma | Seed 42 | Seed 43 | Seed 44 | Moyenne | Ecart-type |
|---|---:|---:|---:|---:|---:|---:|
| E5d | 0,99 | 4,38 | -3,25 | 5,06 | 2,0633 | 4,6140 |
| E9a | 0,90 | -2,57 | -2,01 | -12,50 | -5,6933 | 5,9014 |
| E9b | 0,95 | 1,63 | 1,53 | -1,62 | 0,5133 | 1,8482 |
| E9c | 0,98 | -14,29 | -5,90 | -1,57 | -7,2533 | 6,4671 |
| E9d | 0,995 | -6,78 | 1,53 | 4,05 | -0,4000 | 5,6671 |

| Agent | Gain moyen vs E5d (points) | Changements moyens | Fréquence (%) |
|---|---:|---:|---:|
| E5d | 0 | 53,67 | 7,2230 |
| E9a | -7,7567 | 167,00 | 22,4764 |
| E9b | -1,5500 | 53,00 | 7,1332 |
| E9c | -9,3167 | 285,33 | 38,4029 |
| E9d | -2,4633 | 17,67 | 2,3777 |

### Conclusion intermédiaire

E5d conserve le meilleur rendement moyen sur V4.

E9b présente la plus faible dispersion entre graines.
E9d présente la plus faible fréquence de changement
de position.

Aucune variante E9 ne dépasse E5d en moyenne sur V4.

La dispersion entre graines ne constitue pas une
mesure directe du risque financier. Les barres
d'erreur représentent un écart-type et non un
intervalle de confiance.

Les quatre variantes seront conservées pour les
36 entraînements complémentaires sur V1, V2 et V3.

Aucun choix définitif de Gamma à ce stade.

### Reproductibilité

- Script : src/analyze_gamma.py
- Commande : `uv run python -m src.analyze_gamma --scope v4`
- [CSV de synthèse](results/gamma_v4/)
- [Graphiques V4](figures/gamma_v4/)

Utiliser un espace distinct sans les dossiers de
sortie existants pour reproduire les analyses.

### Etat actuel du projet

- 27 configurations expérimentales.
- 163 entraînements complets hors smoke tests.
- 13 040 000 interactions d'apprentissage.
- 87 tests réussis.
- 44 graphiques.
- E8 terminée et intégrée dans main.
- E9 : implémentation, tests et V4 terminés.
- Prochain jalon : robustesse temporelle E9 sur V1-V3.
- Modèle officiel, configuration et CSV de remise figés.
- Les bilans antérieurs sont conservés comme historique.

## E9 - Bilan complet du discount factor (v2.13)

**Date :** 29 novembre 2026.

### Statut et protocole

E9 est terminée expérimentalement. Les bilans précédents
sont conservés à titre historique.

- Double DQN, replay uniforme sans remise.
- E5d : Gamma 0,99 (contrôle historique).
- E9a : Gamma 0,90.
- E9b : Gamma 0,95.
- E9c : Gamma 0,98.
- E9d : Gamma 0,995.
- Architecture 7-128-128-5, CPU.
- 18 181 paramètres par réseau.
- Graines 42, 43 et 44.
- Quatre fenêtres internes V1 à V4.
- 80 000 interactions par entraînement.
- 19 751 mises à jour par entraînement E9.
- 48 nouveaux entraînements et 12 contrôles E5d.
- 60 modèles comparés.
- 43 860 transitions financières analysées.
- Aucun accès au test officiel pour la sélection.

### Robustesse temporelle

Rendements issus de l'évaluateur historique arrondi.

| Agent | Gamma | Moyenne (%) | Ecart-type (pts) | Minimum (%) | Maximum (%) | Gain vs E5d (pts) | Marché battu | E5d battu |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E5d | 0,990 | 0,2842 | 9,7478 | -23,0000 | 17,8800 | 0,0000 | 7/12 | 0/12 |
| E9a | 0,900 | -3,4150 | 12,2763 | -35,8400 | 15,7300 | -3,6992 | 3/12 | 4/12 |
| E9b | 0,950 | -2,4200 | 4,9072 | -8,6800 | 8,7400 | -2,7042 | 7/12 | 4/12 |
| E9c | 0,980 | -4,3358 | 11,3279 | -32,7000 | 6,3400 | -4,6200 | 7/12 | 3/12 |
| E9d | 0,995 | 1,5808 | 8,3987 | -11,6800 | 20,2400 | 1,2967 | 10/12 | 6/12 |

### Rendements nets exacts par fenêtre (%)

| Agent | V1 | V2 | V3 | V4 |
| --- | --- | --- | --- | --- |
| E5d | 0,4614 | -3,9957 | 2,6064 | 2,0673 |
| E9a | 1,7465 | -6,0749 | -3,6320 | -5,6939 |
| E9b | -0,8719 | -4,7391 | -4,5778 | 0,5146 |
| E9c | 4,2422 | -16,0305 | 1,6927 | -7,2551 |
| E9d | 5,7860 | 0,2254 | 0,7109 | -0,3963 |

### Rendements nets et risques financiers

| Agent | Rendement (%) | Drawdown (%) | Volatilité horaire (%) | Sharpe | Sortino |
| --- | --- | --- | --- | --- | --- |
| E5d | 0,2849 | 10,9383 | 0,3721 | 0,002348 | 0,004452 |
| E9a | -3,4136 | 12,9274 | 0,4663 | -0,005097 | -0,005199 |
| E9b | -2,4186 | 10,7454 | 0,4033 | -0,010431 | -0,014449 |
| E9c | -4,3377 | 12,5065 | 0,3966 | -0,010811 | -0,012412 |
| E9d | 1,5815 | 9,3410 | 0,3804 | -0,000970 | 0,000504 |

Ratios horaires non annualisés, taux sans risque nul.
Les indicateurs sont moyennés entre validations.

### Décomposition du P&L

Montants moyens en USDT, capital initial de 1 000 USDT.
P&L net = Holding P&L - commissions + intérêts nets.

| Agent | Holding P&L | Commissions | Intérêts nets | P&L net |
| --- | --- | --- | --- | --- |
| E5d | 15,7225 | 12,8361 | -0,0375 | 2,8489 |
| E9a | -4,7579 | 29,3676 | -0,0104 | -34,1358 |
| E9b | -13,6993 | 10,4587 | -0,0276 | -24,1856 |
| E9c | -25,4711 | 17,8914 | -0,0144 | -43,3769 |
| E9d | 36,5518 | 20,6753 | -0,0617 | 15,8148 |

### Activité de trading et exposition

| Agent | Turnover | Changements (%) | Position cible signée (%) | Position réelle absolue (%) |
| --- | --- | --- | --- | --- |
| E5d | 141,7608 | 12,1602 | -5,0481 | 93,3721 |
| E9a | 334,8204 | 17,8699 | 59,4787 | 116,8460 |
| E9b | 105,8452 | 11,0628 | 55,7734 | 95,8202 |
| E9c | 184,3271 | 13,8868 | 80,3084 | 92,9328 |
| E9d | 199,5329 | 17,1478 | 27,3306 | 100,5699 |

### Distribution exacte des actions (%)

| Agent | Short | Cash | Long 0,5 | Long 1 | Long 2 |
| --- | --- | --- | --- | --- | --- |
| E5d | 49,13 | 7,46 | 21,63 | 9,96 | 11,82 |
| E9a | 30,04 | 8,20 | 9,13 | 20,58 | 32,06 |
| E9b | 20,10 | 15,55 | 22,85 | 19,06 | 22,45 |
| E9c | 6,58 | 24,26 | 12,88 | 32,02 | 24,26 |
| E9d | 37,57 | 8,96 | 18,49 | 15,01 | 19,96 |

### Conclusion scientifique

E9d (Gamma = 0,995) constitue le meilleur candidat
exploratoire de E9 en rendement net moyen.

- Rendement E9d : +1,581481 %.
- Rendement E5d : +0,284889 %.
- Gain exact : +1,296592 point.
- Drawdown moyen E9d : 9,3410 %.
- Drawdown moyen E5d : 10,9383 %.
- Commissions E9d : 20,6753 USDT.
- Commissions E5d : 12,8361 USDT.
- E9d bat le marché dans 10 validations sur 12.
- E9d bat E5d dans 6 comparaisons appariées sur 12.

E9d domine sur V1 et V2 ; E5d domine sur V3 et V4,
parmi les cinq configurations apprenantes étudiées.

E9d améliore le rendement net moyen et le drawdown,
mais augmente les commissions, le turnover et la
fréquence des changements de position.

E5d conserve une volatilité horaire inférieure
et de meilleurs ratios moyens de Sharpe et Sortino.

E9b minimise les commissions, le turnover et la
dispersion des rendements, mais reste non rentable
en moyenne.

Les résultats sont descriptifs. Les fenêtres internes
réutilisées ne constituent pas des tests indépendants.
Aucune supériorité statistique ni généralisation
future ne sont démontrées.

La décomposition des coûts est comptable et ne
constitue pas une simulation contrefactuelle sans frais.

E9d reste un candidat exploratoire.
E5d demeure la référence et le modèle officiel figé.
Aucune nouvelle sélection sur le test officiel.

### Reproductibilité

Commandes à exécuter dans un espace distinct,
avec les poids expérimentaux disponibles et sans
dossiers de sortie préexistants :

    uv run python -m src.analyze_gamma --scope v4
    uv run python -m src.analyze_gamma --scope all
    uv run python -m src.analyze_gamma_diagnostics
    uv run python -m src.plot_gamma_diagnostics
    uv run ruff check src tests
    uv run python -m pytest -q

Résultats disponibles :

- [Synthèse V4](results/gamma_v4/)
- [Robustesse](results/gamma_robustness/)
- [Diagnostics financiers](results/gamma_diagnostics/)
- [Graphiques V4](figures/gamma_v4/)
- [Graphiques de robustesse](figures/gamma_robustness/)
- [Graphiques financiers](figures/gamma_diagnostics/)

### Validation technique

- 60 modèles contrôlés.
- 43 860 transitions réconciliées.
- 10 graphiques financiers.
- Ruff conforme.
- 87 tests réussis.
- Poids, configuration et CSV officiels inchangés.

### État du projet a la cloture de E9

- 27 configurations expérimentales.
- 199 entraînements complets hors smoke tests.
- 15 920 000 interactions d'apprentissage.
- 59 graphiques.
- 87 tests réussis.
- E8 et E9 terminées expérimentalement.
- E9d : candidat exploratoire uniquement.
- E5d : modèle officiel inchangé.
- Prochain jalon : E10, espace des actions.

E10 est repartie de Gamma 0,99 afin d'isoler l'effet
de l'espace des actions. Une combinaison avec
Gamma 0,995 pourra être étudiée séparément.

## E10 - Bilan complet de l'espace des actions (v2.14)

### Protocole

E10 est terminee experimentalement. Les bilans
precedents sont conserves a titre historique.

- Double DQN, Gamma 0.99.
- Replay uniforme sans remise.
- Architecture 7-128-128-N, CPU.
- Graines 42, 43 et 44.
- Quatre fenetres internes V1 a V4.
- 80 000 interactions par entrainement.
- 19 751 mises a jour par entrainement.
- 48 nouveaux entrainements complets E10.
- 12 controles historiques E5d reutilises.
- 60 modeles compares et rejoues.
- 43 860 transitions financieres reconciliees.
- Aucun usage du test officiel pour la selection.

### Espaces des actions

| Agent | Positions | Actions | Parametres |
| --- | --- | ---: | ---: |
| E5d | [-1, 0, 0.5, 1, 2] | 5 | 18181 |
| E10a | [-1, 0, 1] | 3 | 17923 |
| E10b | [0, 0.5, 1] | 3 | 17923 |
| E10c | [-1, -0.5, 0, 0.5, 1] | 5 | 18181 |
| E10d | [-1, -0.5, 0, 0.25, 0.5, 0.75, 1] | 7 | 18439 |

Random utilise les actions disponibles pour chaque
configuration. Cash, Short et BuyAndHold restent
des references historiques communes.

### Robustesse temporelle

Rendements historiques arrondis par l'environnement.

| Agent | Moyenne (%) | Ecart-type (pts) | Minimum (%) | Maximum (%) | Gain vs E5d (pts) |
| --- | ---: | ---: | ---: | ---: | ---: |
| E5d | 0.2842 | 9.7478 | -23.00 | 17.88 | 0.0000 |
| E10a | -4.5875 | 7.2438 | -15.75 | 6.93 | -4.8717 |
| E10b | -2.7725 | 4.1027 | -8.10 | 2.51 | -3.0567 |
| E10c | -2.1008 | 5.6474 | -15.63 | 5.33 | -2.3850 |
| E10d | 1.3092 | 3.7116 | -6.48 | 9.74 | 1.0250 |

### Rendements nets exacts par fenetre (%)

| Agent | V1 | V2 | V3 | V4 |
| --- | ---: | ---: | ---: | ---: |
| E5d | 0.4614 | -3.9957 | 2.6064 | 2.0673 |
| E10a | -4.5109 | -10.5008 | 1.9392 | -5.2739 |
| E10b | 0.5371 | -4.1099 | -4.7258 | -2.7903 |
| E10c | -0.2134 | -6.7874 | 0.6074 | -2.0052 |
| E10d | 2.0673 | 2.0792 | 0.7062 | 0.3883 |

### Rendement et risque financiers

| Agent | Rendement (%) | Drawdown (%) | Volatilite horaire (%) | Sharpe | Sortino |
| --- | ---: | ---: | ---: | ---: | ---: |
| E5d | 0.2849 | 10.9383 | 0.3721 | 0.002348 | 0.004452 |
| E10a | -4.5866 | 11.9302 | 0.3284 | -0.020579 | -0.026951 |
| E10b | -2.7722 | 7.4688 | 0.2581 | -0.010494 | -0.013689 |
| E10c | -2.0996 | 7.7111 | 0.2369 | -0.012441 | -0.016020 |
| E10d | 1.3103 | 6.3146 | 0.2400 | 0.005783 | 0.009504 |

Ratios horaires non annualises, taux sans risque nul.
E10a V2 seed42 reste en Cash. Ses ratios sont
indefinis et conserves en NaN.
Moyennes Sharpe/Sortino : 11 observations pour E10a,
12 pour les autres agents.

### Decomposition du P&L

Moyennes en USDT, capital initial de 1 000 USDT.

| Agent | Holding P&L | Commissions | Interets nets | P&L net |
| --- | ---: | ---: | ---: | ---: |
| E5d | 15.7225 | 12.8361 | -0.0375 | 2.8489 |
| E10a | -25.0931 | 20.6204 | -0.1525 | -45.8661 |
| E10b | -16.1114 | 11.6108 | 0.0000 | -27.7222 |
| E10c | -10.2856 | 10.7038 | -0.0069 | -20.9963 |
| E10d | 19.5530 | 6.4488 | -0.0014 | 13.1028 |

P&L net = Holding P&L - commissions + interets nets.
La decomposition est comptable, non contrefactuelle.

### Activite et exposition

| Agent | Turnover | Changements (%) | Cible signee (%) | Cible absolue (%) | Exposition reelle absolue (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| E5d | 141.7608 | 12.1602 | -5.0481 | 93.3819 | 93.3721 |
| E10a | 214.8175 | 24.1517 | -16.8322 | 78.5581 | 79.7033 |
| E10b | 118.5807 | 25.0164 | 55.3083 | 55.3083 | 55.2346 |
| E10c | 109.1307 | 17.3858 | 18.1012 | 56.6801 | 56.2780 |
| E10d | 62.9266 | 15.0572 | 18.1695 | 62.5168 | 61.7009 |

E10d utilise les sept positions disponibles.
Les positions longues 0.25, 0.5 et 0.75
representent 59.48 % de ses 8 772 decisions.

### Conclusions et limites

E10d est la meilleure configuration de E10.
Elle depasse E5d de 1.025 point en moyenne historique
et de 1.0254 point selon les valorisations exactes.

Elle reduit les commissions d'environ 49.76 %,
le drawdown moyen de 42.27 % et le turnover de 55.61 %.
Les changements plus frequents ne se traduisent
donc pas necessairement par des couts superieurs.

E10d obtient huit validations positives sur douze,
bat le marche neuf fois et E5d six fois.
Elle presente une moyenne positive sur les quatre
fenetres, mais ne bat pas E5d sur chacune.

E9d conserve un rendement moyen superieur (1.5815 %).
E10d presente un meilleur compromis empirique
rendement-risque-couts.

La granularite, les limites de position et la taille
de la couche de sortie changent simultanement.
La superiorite statistique n'est pas demontree.

E9d et E10d restent des candidats exploratoires.
Une combinaison ulterieure pourra etre testee
separement sur les validations internes.
E5d officiel reste fige.

### Reproduction des analyses

    uv run python -m src.analyze_action_space --scope v4
    uv run python -m src.analyze_action_space --scope all
    uv run python -m src.analyze_action_space_diagnostics
    uv run python -m src.plot_action_space_diagnostics

Les scripts refusent d'ecraser les sorties existantes.

- [Resultats V4](results/action_space_v4/)
- [Robustesse](results/action_space_robustness/)
- [Diagnostics financiers](results/action_space_diagnostics/)
- [Graphiques V4](figures/action_space_v4/)
- [Graphiques de robustesse](figures/action_space_robustness/)
- [Graphiques financiers](figures/action_space_diagnostics/)

### Validation technique

- Quatre smoke tests E10.
- 48 entrainements complets E10.
- 60 modeles controles.
- 43 860 transitions financieres reconciliees.
- 18 CSV de synthese et diagnostic E10.
- 23 graphiques E10.
- Ruff conforme.
- 122 tests reussis.
- Poids, configuration et CSV officiels inchanges.

### Etat actuel du projet

- 31 configurations experimentales.
- 247 entrainements complets hors smoke tests.
- 19 760 000 interactions d'apprentissage.
- 82 graphiques.
- 122 tests reussis.
- E8, E9 et E10 terminees experimentalement.
- E5d officiel inchange.
- Prochain jalon : E11, replay, batch, cible et frequence.

E11 repartira du controle historique E5d pour
isoler les effets des nouveaux hyperparametres.

## E11 - Validation V4 (29 novembre 2026)

### Protocole experimental

- Controle historique : E5d.
- Algorithme : DDQN, replay uniforme.
- Gamma : 0.99.
- Positions : -1, 0, 0.5, 1, 2.
- Graines : 42, 43, 44.
- Budget : 80 000 interactions par entrainement.
- CPU et autres hyperparametres E5d conserves.
- Un seul hyperparametre explicite modifie par variante.
- Validation V4 : 17 juillet au 17 aout 2026.
- Aucun nouvel usage du test officiel.

### Resultats V4

| Agent | Parametre modifie | Rendement moyen | Ecart-type | Gain vs E5d |
|---|---|---:|---:|---:|
| E5d | Controle | +2.0633 % | 4.6140 | 0.0000 |
| E11a | Buffer 10000 | -9.5367 % | 13.2188 | -11.6000 |
| E11b | Buffer 25000 | -8.0633 % | 10.2799 | -10.1267 |
| E11c | Buffer 100000 | -1.1933 % | 9.7985 | -3.2567 |
| E11d | Batch 32 | -1.8333 % | 5.8651 | -3.8967 |
| E11e | Batch 128 | -2.3600 % | 3.7487 | -4.4233 |
| E11f | Batch 256 | -3.9100 % | 1.9322 | -5.9733 |
| E11g | Target 100 | -10.1933 % | 9.4173 | -12.2567 |
| E11h | Target 500 | -3.1000 % | 2.2350 | -5.1633 |
| E11i | Target 1000 | -6.1267 % | 3.7570 | -8.1900 |
| E11j | Train freq 1 | -0.2400 % | 3.2116 | -2.3033 |
| E11k | Train freq 8 | -3.2633 % | 6.4654 | -5.3267 |

Rendement du marche : -1.54 %.
Les rendements sont issus des CSV historiques arrondis.
Les gains et ecarts-types sont exprimes en points.

### Budget d'optimisation

- E5d et E11a-i : 19 751 mises a jour par modele.
- E11j : 79 001 mises a jour.
- E11k : 9 876 mises a jour.
- E11f : 5 056 256 transitions echantillonnees.
- E11j : 5 056 064 transitions echantillonnees.
- Les transitions echantillonnees peuvent etre reutilisees.
- Le budget d'interactions est constant, pas le cout de calcul.

### Analyse comportementale

- E11g : 66.49 % de changements d'action.
- E11f : 1.26 % de changements d'action.
- E11f : 141.90 % d'exposition cible absolue.
- E11j : 41.14 % de changements d'action.
- E5d : 7.22 % de changements d'action.
- Les commissions et le risque seront mesures par rejeu.

### Conclusions provisoires

E5d reste le meilleur controle sur V4.
Les onze variantes E11 ont un gain moyen negatif.
E11j est la meilleure nouvelle variante sur cette fenetre.
E11c obtient le meilleur rendement individuel : +10.12 %,
mais presente une dispersion importante.

Aucune superiorite statistique n'est demontree.
Conserver toutes les variantes pour V1, V2 et V3.
Les fenetres restent des validations internes reutilisees.
E5d officiel, ses poids et son CSV restent figes.

### Reproduction

    uv run python -m src.analyze_training_hyperparameters --scope v4

- [Resultats V4](results/training_hyperparameters_v4/)
- [Graphiques V4](figures/training_hyperparameters_v4/)

### Validation et avancement

- 11 smoke tests E11 valides.
- 33 entrainements complets E11 V4.
- 36 modeles analyses avec E5d.
- 2 640 000 nouvelles interactions.
- 799 908 nouvelles mises a jour.
- 7 CSV et 8 PNG E11 V4.
- Ruff conforme et 172 tests reussis.
- Artefacts officiels inchanges.

Etat du projet au jalon E11 V4 :

- 42 configurations experimentales.
- 280 entrainements complets hors smoke tests.
- 22 400 000 interactions d'apprentissage.
- 90 graphiques generes.
- 172 tests reussis.

Prochain jalon : 99 entrainements complementaires
sur V1, V2 et V3, puis analyse des 144 modeles
et diagnostics financiers E11.

## E11 - Bilan complet des hyperparametres (v2.15)

### Protocole

- Controle historique E5d, DDQN avec replay uniforme.
- Quatre fenetres internes V1-V4 et trois graines.
- 80 000 interactions par entrainement, CPU.
- Gamma 0.99 et espace d'actions historique.
- Un seul hyperparametre explicite modifie par variante.
- 132 nouveaux entrainements complets E11.
- 144 modeles analyses, dont 12 controles E5d.
- Aucun nouvel usage du test officiel.

### Resultats financiers exacts

Moyennes sur 12 validations par configuration.
Capital initial : 1000 USDT.
Sharpe et Sortino horaires, non annualises, taux sans risque nul.

| Agent | Net return (%) | MDD (%) | Volatility (%) | Fees (USDT) | Turnover | Sharpe | Sortino |
|---|---:|---:|---:|---:|---:|---:|---:|
| E5d | +0.2849 | 10.9383 | 0.3721 | 12.8361 | 141.7608 | 0.002348 | 0.004452 |
| E11i | -0.1319 | 10.4012 | 0.3559 | 4.3952 | 43.7481 | -0.001840 | -0.000389 |
| E11h | -0.7919 | 9.7296 | 0.3683 | 18.2315 | 191.9265 | 0.001134 | 0.012429 |
| E11d | -2.7676 | 11.9594 | 0.4379 | 48.4662 | 502.2567 | -0.006615 | -0.007779 |
| E11f | -2.9907 | 13.6113 | 0.4773 | 8.1334 | 84.1902 | -0.006495 | -0.006954 |
| E11b | -3.5847 | 12.6075 | 0.3983 | 26.0046 | 272.5750 | -0.011616 | -0.015612 |
| E11c | -4.2263 | 12.3529 | 0.3738 | 12.4323 | 122.8727 | -0.013673 | -0.015432 |
| E11k | -5.4616 | 13.4911 | 0.4397 | 13.9104 | 146.7877 | -0.014147 | -0.018112 |
| E11e | -5.8858 | 14.9618 | 0.5050 | 16.4644 | 167.7900 | -0.014622 | -0.019835 |
| E11j | -6.3713 | 14.8215 | 0.4397 | 33.9444 | 361.9006 | -0.011495 | -0.011880 |
| E11a | -7.4512 | 14.3904 | 0.4495 | 32.1984 | 354.6596 | -0.019380 | -0.026223 |
| E11g | -8.7605 | 16.7263 | 0.4170 | 52.8180 | 572.1772 | -0.026261 | -0.035279 |

### Conclusions scientifiques

E5d conserve le meilleur rendement moyen de E11.
Les valeurs historiques restent preferees pour le
rendement parmi les configurations testees :

- Replay buffer : 50 000.
- Batch size : 64.
- Target update frequency : 250.
- Training frequency : 4.

E11i (cible 1000) est la meilleure nouvelle variante
en rendement moyen, mais ne depasse pas E5d.
Elle reduit les commissions de 65.76 % environ
et le turnover de 69.14 % environ.

E11i gagne 6 validations sur 12 en rendement positif,
bat le marche 5 fois et E5d 5 fois.
Elle reste un candidat exploratoire secondaire.

E11h (cible 500) obtient le plus faible drawdown moyen
de E11 et le meilleur Sortino moyen de E11.

E11d (batch 32) obtient un holding P&L moyen
de +20.8024 USDT, mais paie 48.4662 USDT de commissions.
La decomposition comptable ne constitue pas
une simulation contrefactuelle sans frais.

E11g (cible 100) obtient le pire rendement moyen,
les commissions et le drawdown moyens les plus eleves.

E11j effectue 79 001 mises a jour par entrainement,
contre 19 751 pour E5d.
Sa loss finale moyenne est la plus faible,
mais son rendement net est de -6.3713 % environ.
La loss ne constitue pas une mesure directe
de la qualite financiere de la politique.

### Limites experimentales

- Les fenetres sont des validations internes reutilisees.
- Les trois graines ne constituent pas trois marches independants.
- Aucune superiorite statistique n'est demontree.
- Le budget d'interactions est constant, pas le budget de calcul.
- Modifier train_freq change aussi le nombre de mises a jour
  et de synchronisations du reseau cible.
- Le buffer de 100 000 ne contient que 80 000 transitions au maximum.
- Les transitions echantillonnees incluent leur reutilisation.
- E11g V4 seed42, E11h V2 seed44 et E11k V4 seed42
  restent integralement en cash.
- Les ratios de risque indefinis sont conserves manquants.
  Pour E11g, E11h et E11k, leurs moyennes reposent sur 11 runs.

### Comparaison avec E9 et E10

E9d : rendement net moyen +1.5815 %.
E10d : rendement net moyen +1.3103 %, drawdown 6.3146 %,
commissions 6.4488 USDT.
E11i : commissions 4.3952 USDT, rendement -0.1319 %.

E9d et E10d restent les candidats exploratoires prioritaires.
E11i est un candidat secondaire pour une combinaison
ulterieure separee, eventuellement E14.

E5d officiel reste fige et ses six artefacts sont inchanges.
Aucune nouvelle selection sur le test officiel.

### Reproduction

    uv run python -m src.analyze_training_hyperparameters --scope v4
    uv run python -m src.analyze_training_hyperparameters --scope all
    uv run python -m src.analyze_training_hyperparameters_diagnostics
    uv run python -m src.plot_training_hyperparameters_diagnostics

Les scripts refusent d'ecraser les sorties existantes.
Le rejeu financier requiert les poids experimentaux locaux.

- [Resultats V4](results/training_hyperparameters_v4/)
- [Robustesse](results/training_hyperparameters_robustness/)
- [Diagnostics financiers](results/training_hyperparameters_diagnostics/)
- [Graphiques V4](figures/training_hyperparameters_v4/)
- [Graphiques robustesse](figures/training_hyperparameters_robustness/)
- [Graphiques financiers](figures/training_hyperparameters_diagnostics/)

### Validation technique

- 11 smoke tests E11, exclus du bilan des entrainements.
- 132 nouveaux entrainements complets.
- 10 560 000 nouvelles interactions.
- 3 199 632 nouvelles mises a jour de l'optimiseur.
- 99 entrainements V1-V3 : 35 min 50 s.
- 144 modeles rejoues en 30.58 s.
- 105 264 transitions financieres reconciliees.
- Erreur maximale de reconciliation : 0.0.
- 18 CSV de synthese et diagnostic E11.
- 27 graphiques E11.
- Ruff conforme et 172 tests reussis.

### Etat du projet

- 42 configurations experimentales.
- 379 entrainements complets, dont 378 experimentaux et 1 final.
- 30 320 000 interactions hors smoke tests.
- 109 graphiques.
- 172 tests reussis.
- E8 a E11 terminees experimentalement.

### Prochain jalon

E12 : feature engineering causal, controle E5d
et comparaison avec le momentum E2.

Verifier les indicateurs, la causalite, le warm-up,
les dimensions des observations et l'absence de fuite temporelle.
Conserver la separation officielle et le protocole V1-V4.

## E12 - Validation V4 (30 novembre 2026)

### Protocole

- DDQN, hyperparametres historiques E5d.
- Gamma 0.99, replay uniforme, cinq actions.
- 80 000 interactions par modele, CPU.
- Neuf nouveaux ensembles de features causales.
- E12m : momentum historique reentraine avec E5d.
- Neuf jeux de donnees de 8760 lignes.
- 168 heures de prechauffage.
- Graines 42, 43 et 44.
- Aucun usage supplementaire du test officiel.

### Validation technique

- 53 nouveaux tests et 225 tests globaux.
- 9 smoke tests reussis, exclus des compteurs.
- 27 nouveaux entrainements V4.
- 2 160 000 nouvelles interactions.
- 533 277 mises a jour de l'optimiseur.
- 30 modeles compares, 22 290 decisions.
- 7 CSV et 7 graphiques.
- Artefacts officiels inchanges.

### Resultats V4

| Agent | Features | State dim | Parameters | Mean return (%) | SD | Gain vs E5d (pp) | Action changes (%) |
|---|---|---:|---:|---:|---:|---:|---:|
| E5d | base | 7 | 18181 | +2.0633 | 4.6140 | +0.0000 | 7.2230 |
| E12a | e12_returns | 10 | 18565 | +0.7967 | 2.4150 | -1.2667 | 1.1216 |
| E12f | e12_volume | 10 | 18565 | -0.2633 | 8.5314 | -2.3267 | 40.8255 |
| E12g | e12_candles | 11 | 18693 | -0.5933 | 2.1602 | -2.6567 | 0.4486 |
| E12c | e12_rsi | 9 | 18437 | -3.4133 | 4.3279 | -5.4767 | 15.9713 |
| E12h | e12_combined | 30 | 21125 | -5.1900 | 6.1933 | -7.2533 | 51.8618 |
| E12d | e12_volatility | 11 | 18693 | -6.2767 | 7.2580 | -8.3400 | 35.8008 |
| E12e | e12_macd | 10 | 18565 | -8.8433 | 8.2143 | -10.9067 | 31.7183 |
| E12m | e12_momentum | 10 | 18565 | -13.5400 | 10.5085 | -15.6033 | 49.9776 |
| E12b | e12_trend | 11 | 18693 | -16.0500 | 14.6858 | -18.1133 | 65.7694 |

### Conclusions provisoires

E5d conserve le meilleur rendement moyen.
E12a est la meilleure nouvelle variante.
E12g presente le plus faible ecart-type entre graines.
E12a et E12g ont des politiques presque statiques.
E12b presente une frequence elevee de changements.
Les couts financiers seront examines separement.

E12h comporte 21 125 parametres contre 18 181
pour E5d. L'enrichissement des observations modifie
aussi la capacite du reseau.

Aucune variante n'est eliminee sur la seule fenetre V4.
Aucune superiorite statistique n'est demontree.

### Reproduction

    uv run python -m src.prepare_features
    uv run python -m src.analyze_feature_engineering --scope v4

- [Resultats V4](results/feature_engineering_v4/)
- [Graphiques V4](figures/feature_engineering_v4/)

### Etat du projet

- 51 configurations experimentales.
- 406 entrainements complets.
- 32 480 000 interactions hors smoke tests.
- 225 tests reussis.
- 116 graphiques.
- Prochain jalon : 81 entrainements V1-V3.

## E12 - Robustesse et diagnostics financiers (30 novembre 2026)

### Protocole et validation

- 9 nouvelles configurations de features causales.
- 4 fenetres chronologiques V1-V4.
- 3 graines : 42, 43 et 44.
- 108 nouveaux entrainements complets.
- 27 entrainements V4 et 81 entrainements V1-V3.
- 80 000 interactions par entrainement.
- 8 640 000 nouvelles interactions.
- 2 133 108 mises a jour de l'optimiseur.
- 120 modeles compares, dont 12 controles E5d.
- 87 720 decisions et transitions financieres.
- 225 tests reussis et Ruff conforme.
- Artefacts officiels strictement inchanges.
- Aucun nouvel usage de la periode officielle.

### Temps mesures

- 81 entrainements : 23 min 43.639 s.
- Analyse globale : 4.302 s.
- Rejeu financier : 26.248 s.

### Robustesse globale

Les rendements suivants utilisent les valeurs arrondies
des CSV historiques de validation.

| Agent | Return (%) | SD | Worst (%) | Gain vs E5d (pp) | Positive | Market wins | E5d wins |
|---|---:|---:|---:|---:|---:|---:|---:|
| E12d | +1.2950 | 9.1716 | -14.6000 | +1.0108 | 7/12 | 8/12 | 6/12 |
| E5d | +0.2842 | 9.7478 | -23.0000 | +0.0000 | 7/12 | 7/12 | 0/12 |
| E12c | -0.3508 | 10.0181 | -22.2800 | -0.6350 | 6/12 | 7/12 | 4/12 |
| E12g | -0.7683 | 9.5081 | -19.1600 | -1.0525 | 6/12 | 4/12 | 5/12 |
| E12h | -2.4217 | 12.2022 | -29.8000 | -2.7058 | 5/12 | 7/12 | 5/12 |
| E12f | -3.2583 | 9.1744 | -24.0100 | -3.5425 | 5/12 | 6/12 | 4/12 |
| E12m | -4.2917 | 14.8543 | -35.8600 | -4.5758 | 5/12 | 7/12 | 5/12 |
| E12e | -7.6833 | 8.8505 | -27.9200 | -7.9675 | 2/12 | 3/12 | 2/12 |
| E12b | -8.5983 | 15.2722 | -39.6600 | -8.8825 | 2/12 | 5/12 | 3/12 |
| E12a | -9.2833 | 12.7043 | -40.2200 | -9.5675 | 3/12 | 5/12 | 2/12 |

### Diagnostics financiers

Rendements nets exacts, calcules a partir des
valorisations du portefeuille. Capital initial : 1000 USDT.

| Agent | Net return (%) | MDD (%) | Hourly vol (%) | Fees (USDT) | Turnover | Sharpe | Sortino |
|---|---:|---:|---:|---:|---:|---:|---:|
| E12d | +1.2957 | 11.6811 | 0.4619 | 52.9088 | 550.8686 | 0.002535 | 0.009379 |
| E5d | +0.2849 | 10.9383 | 0.3721 | 12.8361 | 141.7608 | 0.002348 | 0.004452 |
| E12c | -0.3514 | 10.6055 | 0.3822 | 22.1523 | 225.8845 | -0.005438 | -0.004816 |
| E12g | -0.7693 | 10.1532 | 0.3481 | 26.5114 | 278.4765 | -0.001178 | 0.002083 |
| E12h | -2.4222 | 12.7426 | 0.4260 | 38.5236 | 388.0307 | -0.007794 | -0.008213 |
| E12f | -3.2577 | 14.2352 | 0.4949 | 39.9317 | 412.6853 | -0.006550 | -0.008069 |
| E12m | -4.2915 | 14.1557 | 0.4268 | 25.7105 | 276.6606 | -0.019846 | -0.022852 |
| E12e | -7.6830 | 14.5384 | 0.4088 | 16.6933 | 176.0797 | -0.023562 | -0.030496 |
| E12b | -8.5987 | 18.5104 | 0.4540 | 51.1625 | 567.7511 | -0.022933 | -0.027381 |
| E12a | -9.2828 | 15.6282 | 0.3922 | 36.4348 | 431.8909 | -0.021991 | -0.021610 |

Les ratios Sharpe et Sortino sont horaires,
non annualises, avec un taux sans risque nul.

### Rendements nets exacts par fenetre

| Agent | V1 (%) | V2 (%) | V3 (%) | V4 (%) |
|---|---:|---:|---:|---:|
| E12d | +5.6551 | +2.7381 | +3.0672 | -6.2775 |
| E5d | +0.4614 | -3.9957 | +2.6064 | +2.0673 |
| E12c | -1.1345 | +0.8813 | +2.2603 | -3.4128 |
| E12g | -2.2607 | +1.9536 | -2.1735 | -0.5967 |
| E12h | +7.6801 | -7.4017 | -4.7753 | -5.1919 |
| E12f | +5.4835 | -12.6471 | -5.6056 | -0.2616 |
| E12m | +6.7731 | -8.4106 | -1.9863 | -13.5424 |
| E12e | -1.0349 | -18.0666 | -2.7849 | -8.8457 |
| E12b | -1.9875 | -11.6869 | -4.6694 | -16.0508 |
| E12a | -8.7586 | -11.0107 | -18.1572 | +0.7953 |

### Analyse scientifique

- E12d est la seule variante E12 a depasser E5d en moyenne : +1.010830 point.
- E12d gagne 6/12 comparaisons appariees et 8/12 comparaisons au marche.
- E12d est positif sur 7/12 experiences.
- E12d depasse E5d en moyenne sur V1, V2 et V3, mais pas sur V4.
- Le gain apparie de V2 seed44 (+35.16 points) pese fortement sur la moyenne.
- Commissions E12d : 52.908760 USDT contre 12.836119 pour E5d.
- Holding P&L E12d : 65.903310 USDT.
- Interets nets : -0.037362 USDT.
- P&L net E12d : 12.957188 USDT.
- Les commissions representent 80.28% du holding P&L.
- Cette decomposition comptable ne constitue pas un contrefactuel sans frais.
- E12g presente le plus faible drawdown moyen et la plus faible volatilite horaire de cette phase.
- E12h montre que davantage de features ne garantissent pas une meilleure performance.
- Toutes les variantes E12 changent plus souvent de position qu'E5d en moyenne.
- La variation du nombre de features modifie egalement la capacite du reseau.
- E12m recontrole le momentum avec les hyperparametres E5d.

### Comparaison inter-phases

- E9d : rendement +1.581481%, MDD 9.341037%, commissions 20.675258 USDT, turnover 199.532917.
- E10d : rendement +1.310276%, MDD 6.3146%, commissions 6.448782 USDT, turnover 62.926553.
- E12d : rendement +1.295719%, MDD 11.681058%, commissions 52.908760 USDT.
- E10d conserve le meilleur compromis empirique entre rendement, risque et couts parmi ces candidats.
- E12d demeure un candidat exploratoire pour une combinaison ulterieure.
- Aucune superiorite statistique n'est demontree.
- Les fenetres internes ont deja servi au developpement.
- Le modele officiel E5d, seed42, reste fige.

### Reproduction

    uv run python -m src.prepare_features
    uv run python -m src.analyze_feature_engineering --scope all
    uv run python -m src.analyze_feature_engineering_diagnostics
    uv run python -m src.plot_feature_engineering_diagnostics
    uv run ruff check src tests
    uv run python -m pytest -q

Ces analyses necessitent les poids experimentaux locaux.
Utiliser des dossiers de sortie absents pour reproduire les analyses.

- [Robustesse](results/feature_engineering_robustness/)
- [Graphiques de robustesse](figures/feature_engineering_robustness/)
- [Diagnostics financiers](results/feature_engineering_diagnostics/)
- [Graphiques financiers](figures/feature_engineering_diagnostics/)

### Etat consolide du projet

- 51 configurations experimentales.
- 487 entrainements complets : 486 experimentaux et 1 final.
- 38 960 000 interactions hors smoke tests.
- 225 tests reussis.
- 134 graphiques generes.
- E12 terminee experimentalement.
- Prochain jalon : audit d'integration, puis E13.

### E13 - Prochaines investigations

Etudier les budgets d'apprentissage, les conditions
initiales, les periodes d'entrainement, les checkpoints
et la distinction terminaison/troncature.

Auditer d'abord les donnees disponibles et le code.
Conserver le protocole chronologique, le controle E5d
et la protection du modele officiel.
