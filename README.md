# Deep Reinforcement Learning in Trading Environment

**Équipe du projet : Charles Scannavino et Jonathan Bouniol.**

**Albert School · MSA-DAT07-07 · Version 2.17 · BTC/USDT horaire (`gym-trading-env==0.3.5`)**

Agent de trading horaire sur **BTC/USDT** entraîné par apprentissage par renforcement profond (*DQN*, *Double DQN*, *Prioritized Experience Replay*) dans le cadre du projet de cours basé sur le **TD n° 3 du cours (DQN / Double DQN)**.
Le dépôt consolide **51 configurations expérimentales**, **487 entraînements complets** (`38,96 M` d'interactions hors *smoke tests*) et **134 graphiques** reproductibles.
Le modèle officiel **`E5d`** (gelé avant toute mesure finale) atteint **`+8,93 %`** sur la fenêtre officielle contre **`+21,12 %`** pour le marché, et fait l'objet d'un diagnostic comptable complet.


[Contexte](CONTEXT.md) · [Avancement](AVANCEMENT.md) · [Analyse complémentaire](Analyse%20compl%C3%A9mentaire%20plan.md)

---

## Architecture & Pipeline

```mermaid
flowchart LR
    A["Binance API BTC/USDT 1h (9 672 bougies)"] --> B["Features Causales (OHLCV + Momentum E2)"]
    B --> C["Splits Chronologiques V1-V4 & Test Gelé"]
    C --> D["Agents DRL (DQN / Double DQN / PER)"]
    D --> E["Évaluation Officielle & Attribution des Coûts"]
```

- **Séparation stricte** : l'entraînement s'arrête le `17 août 2026 00:00 UTC` (`8 760` bougies) ; la fenêtre officielle (`17 août – 17 septembre 2026`, `744` bougies) est réservée au modèle figé `E5d`, sans aucune re-sélection post-test.
- **Socle partagé DRY** : la configuration, les entrées/sorties atomiques, les diagnostics comptables, les graphiques headless, les statistiques avancées et le *stress-test* réaliste des coûts sont factorisés sous [`src/rl_trading/`](src/rl_trading/).

---

## Résultats clés & Visuels

### Jalons expérimentaux sur les quatre fenêtres internes (`V1–V4`)

Moyennes arithmétiques sur `12` validations par configuration (`4` fenêtres × `3` graines `42/43/44`, capital initial `1 000 USDT`). Les commissions sont exprimées en coût positif (`P&L net = Holding P&L - Commissions + Intérêts nets`).

| Configuration | Facteur étudié | Rendement moy. (%) | Écart-type (pts) | MaxDD moy. (%) | Commissions moy. (USDT) | Statut |
|---|---|---:|---:|---:|---:|---|
| **B0** | DQN uniforme (baseline) | `-11,27` | `12,73` | — | — | Référence initiale |
| **E1** | Double DQN | `-2,62` | `12,62` | — | — | Référence intermédiaire |
| **E5d** | DDQN `epsilon_min = 0,10` | **`+0,28`** | `9,75` | `10,94` | `12,84` | **Modèle officiel gelé** |
| **E8b** | PER (`alpha = 0,6`, `beta = 0,4 -> 1`) | `-7,01` | `10,39` | `13,35` | `29,49` | Exploratoire (non retenu) |
| **E9d** | Discount factor `gamma = 0,995` | **`+1,58`** | `8,40` | `9,34` | `20,68` | Exploratoire prioritaire¹ |
| **E10d** | 7 positions sans levier `[-1..+1]` | **`+1,31`** | **`3,71`** | **`6,31`** | `6,45` | Exploratoire prioritaire |
| **E11i** | Synchronisation cible `1 000` | `-0,13` | `10,02` | `10,40` | **`4,40`** | Exploratoire secondaire |
| **E12d** | Features de volatilite | **`+1,30`** | `9,17` | `11,68` | `52,91` | Exploratoire prioritaire |
| *Short (-100 %)* | Exposition courte constante | `+3,96` | `7,63` | — | — | Repère non apprenant |
| *Cash (0 %)* | Exposition nulle | `0,00` | `0,00` | — | — | Repère non apprenant |
| *Buy & Hold (+100 %)* | Exposition longue constante | `-3,98` | `7,63` | — | — | Repère non apprenant |

> ¹ *Transparence statistique* : sur `E9d`, un run (`R_V3_E9d_seed44`) reste `100 %` en Cash (volatilité horaire nulle), si bien que ses moyennes de Sharpe et Sortino reposent sur `n = 11/12` runs valides (même phénomène sur `E10a` et `E11g/h/k`). Le rendement moyen du marché sur `V1–V4` est de `-3,97 %`. Le détail des 51 configurations figure dans [`docs/experiments.md`](docs/experiments.md).

### Test officiel gelé (`E5d`, 17 août – 17 septembre 2026)

| Indicateur (moyenne sur 10 épisodes, `743` transitions) | Modèle officiel `E5d` | Marché BTC/USDT | Lecture |
|---|---:|---:|---|
| Rendement net (`eval/evaluation_results.csv`) | **`+8,93 %`** (`+8,927 %`) | **`+21,12 %`** | Excès `-12,19 pts` (`10/10` positifs, `0/10` > marché) |
| Maximum Drawdown | `14,69 %` | `7,71 %` | `1,91×` le drawdown du marché |
| Commissions cumulées (`1 bps` / trade) | `121,17 USDT` (`12,12 %`) | — | Absorbent `57,57 %` du Holding P&L (`+210,46 USDT`) |
| Activité & Turnover cumulé | `474,9` chang. · **`1 094×`** | — | Cycle oscillatoire `-1 <-> +1/+2` (`0 %` Cash) |

> **Nuance scientifique** : aucune supériorité statistique des agents DRL sur des règles simples n'est démontrée (`Short` domine les fenêtres baissières `V1–V4`, `Buy & Hold` domine le mois officiel haussier). En outre, `gym-trading-env==0.3.5` simule des frais bas (`1 bps`), n'intègre pas de *slippage* et écrase les passifs d'intérêts d'emprunt au lieu de les cumuler — limites quantifiées dans [`docs/diagnostics.md`](docs/diagnostics.md).

### Synthèse des campagnes exploratoires (`E8–E12`)

Conduites **après gel du modèle officiel** sur `V1–V4` (`384` entraînements supplémentaires, sans accès au test officiel) :

- **`E8` (PER)** : aucune variante PER ne dépasse `E5d` (`-4,86 %` à `-7,01 %`) ; `E8a` multiplie les commissions par `4,14×`.
- **`E9` (Gamma)** : `E9d` ($\gamma = 0,995$) porte le rendement moyen à **`+1,58 %`** (`10/12` > marché, MaxDD `9,34 %`), au prix de commissions accrues (`+61,1 %`).
- **`E10` (Actions)** : `E10d` (`7` positions sans levier `[-1..+1]`) obtient le meilleur compromis empirique (**`+1,31 %`**, MaxDD **`-42,3 %`**, commissions **`-49,8 %`**, `4/4` fenêtres positives).
- **`E11` (Hyperparamètres)** : `E5d` conserve le meilleur rendement moyen ; `E11i` (`target_update = 1 000`) réduit les commissions de **`65,8 %`** (`4,40 USDT`) et le turnover de `69,1 %`.

- **`E12` (Features)** : `E12d` obtient un rendement net moyen
  de **`+1,296 %`**, avec un drawdown de `11,68 %` et
  `52,91 USDT` de commissions. E10d conserve le meilleur
  compromis empirique rendement-risque-couts.

### Intégrité des artefacts officiels gelés

Les six artefacts de remise — [`results/final/dqn.pt`](results/final/dqn.pt) (`75 429` octets, SHA-256 `a83a1791...cec3a6`), [`results/final/model_sha256.txt`](results/final/model_sha256.txt), [`results/final/config.json`](results/final/config.json), [`results/final/training.csv`](results/final/training.csv), [`results/final/evaluation_smoke.csv`](results/final/evaluation_smoke.csv) et [`eval/evaluation_results.csv`](eval/evaluation_results.csv) — ainsi que la fonction `evaluate_agent` dans [`src/teacher_evaluator.py`](src/teacher_evaluator.py) sont protégés et vérifiés par empreinte cryptographique avant tout diagnostic.

![Évaluation officielle vs marché](figures/official/portfolio_vs_market.png)

![Attribution de performance et coûts](figures/cost_analysis/performance_attribution.png)

![Robustesse multi-fenêtres](figures/experiments/robustness_heatmap.png)

---

## Quickstart reproductible (`uv`)

Toutes les commandes s'exécutent depuis la racine du dépôt exclusivement via **`uv`** (Python `3.12` verrouillé, CPU par défaut ; l'étape 2 télécharge les bougies BTC/USDT depuis l'API publique Spot de Binance sans clé d'authentification).

### 1. Installer l'environnement verrouillé

```bash
uv python install 3.12 && uv sync --locked
```

### 2. Préparer les données BTC/USDT et les découpages causaux

```bash
uv run python -m src.prepare_data && uv run python -m src.split_data && uv run python -m src.prepare_momentum
uv run python -m src.prepare_features
```

### 3. Lancer la suite de tests

```bash
uv run pytest -q
```

> Les tests unitaires et d'invariants RL s'exécutent **hors-ligne** sur données synthétiques. Les tests marqués `@pytest.mark.data` valident automatiquement les fichiers `data/processed/*.pkl` dès que l'étape 2 a été exécutée.

### 4. Exécuter un entraînement *smoke* reproductible

```bash
uv run python -m src.train --algorithm ddqn --run-id demo_smoke_seed42 --steps 1200 --seed 42
```

### 5. Analyses, diagnostics, stress-test & drapeaux RL V2 (opt-in)

Les scripts d'analyse refusent d'écraser les sorties publiées ; passez `--output-dir` pour exécuter une reproduction propre :

```bash
# Synthèses historiques et robustesse (sans réentraîner)
uv run python -m src.analyze_v4_experiments --output-dir /tmp/v4_regen
uv run python -m src.analyze_robustness --output-dir /tmp/robustness_regen

# Diagnostics du modèle officiel gelé, coûts et graphiques
uv run python -m src.analyze_final --period official --output-dir /tmp/final_diag
uv run python -m src.analyze_costs --period official --output-dir /tmp/cost_diag
uv run python -m src.plot_experiments --output-dir /tmp/exp_plots
uv run python -m src.plot_costs --output-dir /tmp/cost_plots

# Stress-test réaliste des coûts (frais 1-15 bps, slippage, intérêts cumulés, funding)
uv run python -m src.stress_test_costs --output-dir /tmp/stress_test
```

Les améliorations **RL V2** sont disponibles sur `src.train` en mode **opt-in** (inactives par défaut pour préserver la compatibilité historique de `B0–E12` et interdites en mode `final_training=True` via `src.train_final`) :

```bash
uv run python -m src.train --algorithm ddqn --replay per --run-id demo_v2_seed42 --steps 1200 --seed 42 \
  --bootstrap-on-truncation --loss huber --grad-clip 10.0 --layer-norm \
  --per-stratified --per-is-norm batch --output-dir /tmp/demo_v2
```

| Drapeau RL V2 (opt-in) | Effet principal |
|---|---|
| `--bootstrap-on-truncation` | Dissocie `terminated` (faillite) et `truncated` (fin de fenêtre) dans la cible Bellman |
| `--loss huber` · `--grad-clip` · `--layer-norm` | Stabilise les gradients et les activations face aux chocs extrêmes BTC/USDT |
| `--per-stratified` · `--per-is-norm batch` | Échantillonnage PER stratifié et normalisation IS par mini-batch (Schaul et al., 2015) |
| `--output-dir` | Dirige les artefacts vers un répertoire isolé sans jamais écraser les résultats publiés |

Le catalogue complet des commandes CLI (E8–E11, évaluation officielle, régénération) figure dans [`docs/diagnostics.md`](docs/diagnostics.md).

---

## Carte du dépôt

| Chemin | Rôle |
|---|---|
| [`src/rl_trading/`](src/rl_trading/) | Socle partagé DRY : configuration, I/O atomiques, normalisation causale, statistiques, moteur de diagnostics, graphiques headless, *stress-test* coûts |
| [`src/agents/`](src/agents/) | Implémentations `DQNAgent`, `DoubleDQNAgent`, `PrioritizedDoubleDQNAgent` (PER) et baselines (`BuyAndHold`, `Short`, `Cash`, `Random`, `EMACrossover`, `MomentumSign`) |
| [`src/train.py`](src/train.py) · [`src/train_final.py`](src/train_final.py) | Boucle d'entraînement configurable (historique `B0–E12` + drapeaux RL V2 opt-in) et réentraînement final protégé |
| [`src/trading_env.py`](src/trading_env.py) · [`src/validation.py`](src/validation.py) | Construction causale des fenêtres `V1–V4`, gestion des features et évaluation interne *greedy* |
| [`src/teacher_evaluator.py`](src/teacher_evaluator.py) · [`src/evaluate_final.py`](src/evaluate_final.py) | Évaluateur enseignant conservé *verbatim* et script vérifiant l'intégrité SHA-256 avant export officiel |
| [`src/analyze_v4_experiments.py`](src/analyze_v4_experiments.py) · [`src/stress_test_costs.py`](src/stress_test_costs.py) | Régénération déterministe des synthèses `B0–E7` et évaluateur de *stress-test* coûts réalistes |
| [`src/`](src/) (`analyze_*.py`, `plot_*.py`) | Wrappers déclaratifs d'analyse et de visualisation pour robustesse, coûts, E8 (PER), E9 (Gamma), E10 (Actions) et E11 (Hyperparamètres) |
| [`tests/`](tests/) | Suite Pytest hermétique hors-ligne (`@pytest.mark.data` pour les contrôles sur données locales), invariants Bellman/PER et réconciliation comptable |
| [`docs/`](docs/) | Documentation scientifique structurée (source unique de vérité sans duplication) |
| [`eval/evaluation_results.csv`](eval/evaluation_results.csv) | Livrable officiel figé produit par `evaluate_agent` (`10` épisodes, `6` colonnes) |
| [`results/`](results/) · [`figures/`](figures/) | Résultats CSV publiés (`B0–E12`, modèle gelé `results/final/`) et `134` graphiques PNG |

---

## Documentation détaillée & Qualité

| Document | Contenu |
|---|---|
| [`docs/protocol.md`](docs/protocol.md) | Consignes Albert School, barème, formulation MDP, pipeline OHLCV causal, splits `V1–V4` et règles anti-fuite |
| [`docs/experiments.md`](docs/experiments.md) | Synthèse complète des 51 configurations (`B0`, `E1–E11`), robustesse `V1–V4`, E8–E11 et limites statistiques |
| [`docs/diagnostics.md`](docs/diagnostics.md) | Modèle figé `E5d`, évaluation officielle, cycle `-1 <-> +2`, réconciliation comptable (`err = 0.0`), bug `update_interest`, sensibilité frais et guide CLI |
| [`docs/exploratory-roadmap.md`](docs/exploratory-roadmap.md) | Améliorations RL V2 opt-in, feuille de route `E12–E14` et extensions algorithmiques (Phase 9) |
| [`docs/changelog.md`](docs/changelog.md) | Journal chronologique `v1.0 -> v2.15+`, jalons Git et registre des incidents résolus |

### Contrôles qualité

```bash
uvx ruff check . && uvx ruff format --check .
uv run pytest
```

### Références

- Enseignement : *Deep Reinforcement Learning in Trading Environment* (Albert School, `Project_Instruction_New_Class.ipynb`, **TD n° 3 du cours (DQN / Double DQN)**).
- Environnement & données : [Gym Trading Env](https://gym-trading-env.readthedocs.io/en/latest/) · [API Binance Spot — Klines](https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints#klinecandlestick-data).


## Integration E12 et RL V2

- 313 tests reussis sur les donnees locales.
- 120 modeles historiques rejoues sur V1-V4.
- 87 720 transitions financieres reproduites.
- 4 CSV financiers reproduits (rtol=1e-10, atol=1e-8).
- 4 CSV historiques inchanges par empreinte.
- Aucune nouvelle evaluation officielle.
- Reproductibilite des inferences verifiee dans cet environnement,
  sans preuve de reproductibilite des nouveaux entrainements.

Resultats detailles : [experiences](docs/experiments.md).
Historique documentaire complet : commit `d1fb5c8`.
