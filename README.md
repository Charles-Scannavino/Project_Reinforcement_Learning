# Deep Reinforcement Learning in Trading Environment

Projet académique en binôme — Albert School · MSA-DAT07-07.

**État au 27 novembre 2026 :** pipeline de données et DQN implémentés et testés (15/15 tests). Baseline B0 entraînée avec trois graines ; optimisation à commencer. Aucun résultat d'évaluation officielle.

- [Contexte, consignes et protocole](CONTEXT.md)
- [Avancement et journal expérimental](AVANCEMENT.md)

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

Les références non apprenantes (Random, Buy & Hold, Cash) fourniront un repère descriptif ; elles ne remplacent pas la baseline DRL entraînée. La position initiale nulle est utilisée pour les comparaisons internes, et la configuration officielle sera conservée pour la remise.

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

## 6. Phase 5 — Optimisation expérimentale (prochaine étape)

Partir d'une observation mesurable de B0 ; isoler un facteur modifié et comparer les résultats avec les mêmes dates, graines, coûts et budgets. Pistes : Double DQN pour la surestimation de Q, réglage du taux d'apprentissage ou du réseau cible, normalisation, variables causales supplémentaires, pénalité de changement de position si les coûts pénalisent les résultats. Les choix seront justifiés par les résultats, y compris les essais infructueux. Première expérience proposée E1 : Double DQN, à paramètres, graines et budget identiques à B0 ; comparer les rendements et la stabilité des politiques. Ne pas sélectionner une variante sur le test officiel.

## 7. Phase 6 — Évaluation officielle (prévue)

Figer le modèle et ses paramètres avant d'utiliser le test officiel du 17 août au 17 septembre 2026 (fin exclue). Appeler la fonction `evaluate_agent` du notebook avec l'agent final et l'environnement officiel. L'exemple prévoit 10 épisodes et aucun plafond de pas ; ces épisodes rejouent la même fenêtre de marché. Ne pas sélectionner les hyperparamètres à partir du test.

Fichier de remise attendu : `eval/evaluation_results.csv`, avec l'en-tête exact suivant :

```csv
episode,portfolio_return,market_return,excess_return,steps,total_reward
```

Les rendements sont exprimés sous forme décimale et l'excess return est la différence entre le rendement du portefeuille et celui du marché. Le CSV final n'existe pas encore.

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
│   ├── prepare_data.py
│   ├── split_data.py
│   ├── trading_env.py
│   ├── train.py
│   ├── validation.py
│   └── agents/
│       ├── baselines.py
│       └── dqn.py
├── results/
│   ├── B0_cpu_seed42/
│   ├── B0_cpu_seed43/
│   ├── B0_cpu_seed44/
│   └── B0_smoke_seed42/
│       ├── config.json
│       ├── training.csv
│       └── validation.csv
└── tests/
    ├── test_data.py
    ├── test_dqn.py
    └── test_trading_env.py
```

Les dossiers de données et de modèles sont générés localement. Les notebooks de référence de l'enseignant ne sont pas inclus. Ne versionner ni les environnements virtuels ni les secrets.

## 10. Suivi des phases

| Phase | État |
|---|---|
| 1. Analyse et cadrage | Terminée sur le plan documentaire ; choix expérimentaux à confirmer en binôme |
| 2. Environnement et données | Terminée, tests validés |
| 3. Implémentation DQN | Validée, smoke test publié |
| 4. Entraînement | Terminée, résultats B0 publiés et vérifiés |
| 5. Optimisation | E1 Double DQN proposée |
| 6. Évaluation officielle | À faire |
| 7. Soutenance et remise | À faire |

Actualiser ce README avec les commandes vérifiées, les configurations effectives et les résultats au fur et à mesure. Consigner les preuves et décisions dans [AVANCEMENT.md](AVANCEMENT.md).

## Références

- Notebook officiel : `Project_Instruction_New_Class.ipynb`.
- Cours et corrigé TD3 (DQN et Double DQN).
- [Documentation Gym Trading Env](https://gym-trading-env.readthedocs.io/en/latest/).
- [API Binance — Klines](https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints#klinecandlestick-data).
