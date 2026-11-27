# Deep Reinforcement Learning in Trading Environment

Projet académique en binôme — Albert School · MSA-DAT07-07.

**État au 27 novembre 2026 :** préparation des données terminée et versionnée ; implémentation de la baseline DQN à commencer. Aucun rendement d'agent entraîné ni résultat d'évaluation officielle disponible à ce stade.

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

## 4. Phase 3 — Implémentation de la baseline (prévue)

Le DQN du TD3 est le point de départ proposé : un réseau estime les cinq valeurs Q, un replay buffer fournit des mini-lots et un réseau cible stabilise les mises à jour. En entraînement, la politique est epsilon-greedy ; en validation, `choose_action_eval(state)` retourne l'indice de la valeur Q maximale sans modifier les poids.

Configuration B0 envisagée (non encore validée par l'expérience) :

| Paramètre | Valeur proposée |
|---|---|
| Réseau | 7 → 128 → 128 → 5, ReLU |
| Optimiseur / perte | Adam / MSE |
| Taux d'apprentissage / gamma | 0,0001 / 0,99 |
| Replay buffer / mini-lot | 50 000 / 64 |
| Synchronisation cible | Toutes les 250 mises à jour |
| Préremplissage / fréquence | 1 000 interactions / une mise à jour toutes les 4 interactions |
| Exploration | Epsilon de 1 à 0,05 sur 40 000 interactions après préremplissage |

Les références non apprenantes (Random, Buy & Hold, Cash) fourniront un repère descriptif ; elles ne remplacent pas la baseline DRL entraînée. La position initiale nulle est proposée pour les comparaisons internes, et la configuration officielle sera conservée pour la remise.

Fichiers envisagés, **pas encore présents sur main** : `src/trading_env.py`, `src/agents/dqn.py`, `src/agents/baselines.py`, `src/validation.py`, `src/train.py`, `tests/test_dqn.py`.

## 5. Phase 4 — Entraînement et validation (prévue)

Commencer par un entraînement de vérification de 1 200 interactions, puis, si les tests passent, entraîner la baseline avec un budget proposé de 80 000 interactions pour chacune des graines 42, 43 et 44. Comparer les résultats sur les mêmes 744 bougies de validation interne, à coûts et conditions identiques. Conserver la configuration, le journal d'entraînement, les poids et les résultats par expérience. Mesurer les rendements nets, les actions choisies, les changements de position, les pertes et les fins anticipées.

Les commandes d'entraînement exécutables seront documentées ici après publication et validation des scripts. Les résultats de validation ne sont pas des résultats de test officiel.

## 6. Phase 5 — Optimisation expérimentale (prévue)

Partir d'une observation mesurable de B0 ; isoler un facteur modifié et comparer les résultats avec les mêmes dates, graines, coûts et budgets. Pistes : Double DQN pour la surestimation de Q, réglage du taux d'apprentissage ou du réseau cible, normalisation, variables causales supplémentaires, pénalité de changement de position si les coûts pénalisent les résultats. Les choix seront justifiés par les résultats, y compris les essais infructueux.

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
│   └── split_data.py
└── tests/
    ├── test_data.py
    └── test_trading_env.py
```

Les dossiers de données et de modèles sont générés localement. Les notebooks de référence de l'enseignant ne sont pas inclus. Ne versionner ni les environnements virtuels ni les secrets.

## 10. Suivi des phases

| Phase | État |
|---|---|
| 1. Analyse et cadrage | Terminée sur le plan documentaire ; choix expérimentaux à confirmer en binôme |
| 2. Environnement et données | Terminée, tests validés |
| 3. Implémentation DQN | À commencer |
| 4. Entraînement | À faire |
| 5. Optimisation | À faire |
| 6. Évaluation officielle | À faire |
| 7. Soutenance et remise | À faire |

Actualiser ce README avec les commandes vérifiées, les configurations effectives et les résultats au fur et à mesure. Consigner les preuves et décisions dans [AVANCEMENT.md](AVANCEMENT.md).

## Références

- Notebook officiel : `Project_Instruction_New_Class.ipynb`.
- Cours et corrigé TD3 (DQN et Double DQN).
- [Documentation Gym Trading Env](https://gym-trading-env.readthedocs.io/en/latest/).
- [API Binance — Klines](https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints#klinecandlestick-data).
