# Deep Reinforcement Learning in Trading Environment

**Équipe du projet : Charles Scannavino et Jonathan Bouniol.**

**Albert School · MSA-DAT07-07 · Version 3.0.1 · BTC/USDT horaire (`gym-trading-env==0.3.5`)**

Agent de trading horaire sur **BTC/USDT** entraîné par apprentissage par renforcement profond (*DQN*, *Double DQN*, *Prioritized Experience Replay*) dans le cadre du projet de cours basé sur le **TD n° 3 du cours (DQN / Double DQN)**.
Le recomptage des journaux confirme **1 015 entraînements scientifiques et 84,56 millions d’interactions** hors essais courts et contrôles. E19 consolide sept tables de preuve et six groupes de visuels. Les trois nouvelles figures portent le total à 199 PNG scientifiques.


[Contexte](CONTEXT.md) · [Avancement](AVANCEMENT.md) · [Analyse complémentaire](Analyse%20compl%C3%A9mentaire%20plan.md)

## Recommandations finales et choix des modèles

- **Remise officielle — E5d.** Conserver le modèle et les six artefacts gelés avant l’évaluation. Seul agent appris évalué selon le protocole de remise, E5d rapporte **+8,927 %** contre **+21,120 %** pour le marché, soit **−12,193 points**. Son drawdown moyen atteint 14,695 % et ses commissions moyennes 121,165 USDT.
- **Record expérimental — E13j.** Avec six mois d’historique glissant, il réalise **+32,752251 %** sur V3, graine 44. Sur l’ensemble des douze cellules, sa moyenne est de +3,645 % et sa médiane de +0,161 %. Le record décrit un épisode de validation interne.
- **Référence pour les futurs travaux — E10d.** Sa politique à sept positions rapporte **+1,310 %** en moyenne, avec un drawdown de **6,315 %**, des commissions de **6,449 USDT** et quatre moyennes de fenêtre positives sur quatre pour les graines 42 à 44.
- **Optimisation à conserver — le filtre combiné sur E5d (E14bis).** Sur 28 paires et sept nouvelles graines, il gagne **+3,400 points**, IC bootstrap à 95 % **[+1,737 ; +5,120]**. Le rendement absolu passe de −5,286 % à −1,886 % sur les mêmes périodes internes.

[Tableau comparatif et limites](Analyse%20compl%C3%A9mentaire%20plan.md#recommandations-finales-et-choix-des-mod%C3%A8les) · [Bilan final et sept tableaux](docs/bilan-e19.md) · [Figures scientifiques](docs/figures-e19.md) · [Inventaire v3.0](docs/publication-v3.0.txt) · [Correctif v3.0.1](docs/publication-v3.0.1.txt).

## E17 · Dueling DDQN face à E10d (v2.24)

À budget et hyperparamètres identiques, Dueling atteint **−5,337 %** de rendement net moyen contre **+1,310 %** pour E10d. Il perd 11 des 12 comparaisons, avec un drawdown supérieur de 2,482 points et 14,107 USDT de commissions supplémentaires par épisode. L’écart de détention explique 78,7 % du déficit net. Ces mesures portent sur V1–V4 et les graines 42 à 44. [Bilan E17 et figures](docs/bilan-e17.md) · [Plan de synthèse et de soutenance E19](docs/plan-e19.md).

## E14bis · Confirmation sur de nouvelles graines (v2.23)

Sur les graines 45 à 51, le filtre combiné améliore le rendement net d’E5d de **3,400 points**, IC bootstrap à 95 % **[+1,737 ; +5,120]**. Il réduit la perte moyenne de −5,286 % à −1,886 %, les commissions de 24,048 USDT et le drawdown de 2,446 points. Le gain persiste aux sept retraits individuels. Les fenêtres V1–V4 avaient déjà servi à la sélection. Cette confirmation a précédé la comparaison E17 face à douze témoins E10d. [Bilan financier et figures](docs/bilan-e14bis.md) · [Protocole E17 fixé avant lancement](docs/protocole-e17.md).

## E15 et E16 · Filtres et ensembles (v2.22)

Le filtre combiné sur E5d porte le rendement net moyen de +0,285 % à +1,893 % et réduit les commissions de 66,6 %. Le gain passe à −0,224 point lorsque l’on retire la graine 44. En E16, aucun ensemble n’atteint les critères fixés. Face à E10d, la moyenne des Q à sept actions réduit le drawdown de 1,620 point mais perd 0,296 point de rendement. Les 192 épisodes utilisent exclusivement les quatre fenêtres internes déjà exploitées. [Bilan financier et comparaisons par fenêtre et par graine](docs/bilan-e15-e16.md).

## E14 · Optimisation combinée (v2.21)

Les 384 résultats couvrent 32 configurations, quatre fenêtres internes et trois graines. Sur 1 000 USDT de capital initial, E13j arrive en tête sur le rendement moyen (+3,645 %), avec une dispersion de 15,263 points. E10d (+1,310 %) est positif sur les quatre fenêtres. La meilleure combinaison nouvelle par moyenne, `11010` (+1,824 %), limite le drawdown moyen à 5,145 % et les frais à 4,911 USDT. `10111` (+1,805 %) affiche une médiane supérieure (+2,357 %) et une perte moyenne de 5,956 % en V4.

Le plan réutilise 72 modèles et ajoute 312 entraînements. L’audit des 280 704 transitions réconcilie la valeur du portefeuille, les commissions et l’effet des intérêts. Les comparaisons portent sur des fenêtres de développement déjà exploitées. La suite explorera le filtrage des décisions (E15), les ensembles (E16), puis la confirmation sur de nouvelles graines (E14bis) et la synthèse (E19). [Classement des 32 configurations et protocole](Analyse%20compl%C3%A9mentaire%20plan.md) · [Diagnostics financiers](results/combined_optimization/diagnostics/financial_global.csv) · [Graphiques](results/combined_optimization/diagnostics/figures).

Pour vérifier la grille et ses poids locaux, exécuter `uv run python -c "from studies.combined_audit import audit_e14; print(audit_e14()[1])"`. Pour reproduire les diagnostics et figures, utiliser `uv run python -m studies.analyze_combined --output <nouveau-dossier>` avec les données préparées et les poids expérimentaux locaux.

## E13i - Checkpoint selection (v2.19)

> Synthèse historique au 30 novembre 2026. Les compteurs et les prochaines étapes de cette section correspondent à la version v2.19.

Date : 30 novembre 2026.

**Equipe : Charles Scannavino et Jonathan Bouniol.**

### Protocole et validation

- 12 nouveaux entrainements complets.
- 960 000 interactions d'apprentissage.
- 237 012 mises a jour de l'optimiseur.
- 96 checkpoints candidats.
- 24 politiques Best/Last comparees.
- 17 544 decisions de validation.
- Duree totale : 229.0929412 secondes.
- 321 tests de regression reussis.
- Ruff : aucune erreur.
- Empreintes SHA-256 et poids controles.
- Reproductibilite exacte du smoke test V4.
- Separation chronologique stricte des periodes.
- Aucun nouvel usage du test officiel.

### Resultats globaux

| Indicateur | Best | Last |
|---|---:|---:|
| Rendement moyen (%) | -9.198331 | -6.163329 |
| Ecart-type (%) | 13.218242 | 9.963967 |
| Pire rendement (%) | -34.713919 | -28.828443 |
| Meilleur rendement (%) | 2.396800 | 2.131841 |
| Maximum drawdown (%) | 17.235200 | 12.558732 |
| Checkpoint moyen | 48333.333333 | 80000.000000 |
| Changements d'action (%) | 16.470850 | 19.803797 |
| Turnover moyen | 251.667519 | 242.245287 |

### Gains apparies

- Victoires Best : 3/12.
- Victoires Last : 6/12.
- Egalites : 3/12.
- Gain moyen Best - Last : -3.035003 pp.

| Fenetre | Seed | Best (%) | Last (%) | Gain (pp) |
|---|---:|---:|---:|---:|
| V1 | 42 | -3.745947 | -3.745947 | +0.000000 |
| V1 | 43 | -1.306340 | +2.131841 | -3.438180 |
| V1 | 44 | -2.205068 | +1.491350 | -3.696417 |
| V2 | 42 | -34.713919 | -7.817537 | -26.896382 |
| V2 | 43 | -31.930139 | -16.110009 | -15.820130 |
| V2 | 44 | -22.649481 | -28.828443 | +6.178961 |
| V3 | 42 | -1.369584 | -1.531724 | +0.162140 |
| V3 | 43 | +0.243518 | +0.243518 | +0.000000 |
| V3 | 44 | +2.396800 | -18.662648 | +21.059449 |
| V4 | 42 | -12.234861 | +1.532925 | -13.767787 |
| V4 | 43 | -4.397881 | -4.397881 | +0.000000 |
| V4 | 44 | +1.532925 | +1.734610 | -0.201684 |

### Rendements moyens par fenetre

| Fenetre | Best (%) | Last (%) |
|---|---:|---:|
| V1 | -2.419118 | -0.040919 |
| V2 | -29.764513 | -17.585330 |
| V3 | +0.423578 | -6.650285 |
| V4 | -5.033272 | -0.376782 |

### Frequence de selection

| Checkpoint | Nombre de selections |
|---:|---:|
| 10000 | 0 |
| 20000 | 2 |
| 30000 | 3 |
| 40000 | 2 |
| 50000 | 0 |
| 60000 | 1 |
| 70000 | 1 |
| 80000 | 3 |

### Conclusions scientifiques

- Best degrade le rendement moyen et le drawdown.
- La selection sur un mois ne garantit pas la generalisation sur le mois suivant.
- Conserver Last a 80 000 interactions pour E14.
- E13i utilise un historique raccourci d'un mois.
- Ne pas confondre effet de selection et effet de la duree de l'historique.
- Le protocole realise toujours 80 000 interactions : il ne s'agit pas d'un early stopping effectif.
- Les conclusions restent descriptives.

### Etat consolide du projet

- 60 configurations et protocoles experimentaux.
- 595 entrainements complets.
- 594 entrainements experimentaux et 1 officiel.
- 50 960 000 interactions hors smoke tests.
- 321 tests reussis.
- 159 graphiques publies.
- E13i compte comme un protocole, pas deux entrainements.

### Performances de reference

- E5d officiel : +8.927 %.
- Marche officiel : +21.12 %.
- E5d V1-V4 : +0.284889 %.
- E9d : +1.581481 %.
- E10d : +1.310276 %.
- E12d : +1.295719 %.
- E9d reste le meilleur rendement exploratoire parmi les candidats E8-E13 testes.
- E10d reste le meilleur compromis empirique parmi les candidats identifies.
- Les artefacts officiels restent figes.

### Point de reprise - 1er decembre 2026

- E13a-h : experiences et diagnostics termines.
- E13i : entrainements et controles termines.
- E13i : diagnostics financiers, CSV de synthese et graphiques encore a produire.
- Comparer les poids Last avec E5d de la fenetre precedente pour V2-V4.
- E13j : historique de six mois.
- E13k : historique etendu si les donnees et les consignes l'autorisent.
- E14 : combinaisons controlees de gamma, espace d'actions, volatilite et reseau cible.
- E13a : bootstrap sur troncature, piste secondaire.
- Ne pas reutiliser la periode officielle pour selectionner les agents.

### Reproductibilite

Les poids experimentaux restent locaux dans models/.
Ils doivent etre conserves pour les diagnostics.
Les notebooks, donnees brutes et smoke tests restent exclus des commits.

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

> ¹ *Transparence statistique* : sur `E9d`, un run (`R_V3_E9d_seed44`) reste `100 %` en Cash (volatilité horaire nulle), si bien que ses moyennes de Sharpe et Sortino reposent sur `n = 11/12` runs valides (même phénomène sur `E10a` et `E11g/h/k`). Le rendement moyen du marché sur `V1–V4` est de `-3,97 %`. Le détail des 59 configurations figure dans [`docs/experiments.md`](docs/experiments.md).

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

### 0. Récupérer le projet sur son ordinateur

Prérequis : Git, [uv](https://docs.astral.sh/uv/getting-started/installation/), une connexion Internet pour l'installation et les données Binance, et un accès autorisé au dépôt GitHub privé. Une carte graphique NVIDIA n'est pas nécessaire pour consulter les résultats ou rejouer l'évaluation officielle sur CPU.

Sous Windows (PowerShell), installer Git et uv si nécessaire, puis rouvrir le terminal :

```powershell
winget install --id Git.Git -e
winget install --id astral-sh.uv -e
```

Sous macOS/Linux, installer Git avec le gestionnaire de paquets du système et uv avec la commande suivante si nécessaire :

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Sur les trois systèmes, depuis le dossier parent souhaité :

```bash
git clone --branch main https://github.com/Charles-Scannavino/Project_Reinforcement_Learning.git
cd Project_Reinforcement_Learning
```

S'authentifier avec un compte GitHub autorisé si demandé. Une archive ZIP téléchargée depuis GitHub (Code > Download ZIP), puis extraite, permet également d'utiliser les scripts depuis sa racine. Pour récupérer ultérieurement les mises à jour d'un clone propre : `git pull --ff-only origin main`.

### Consulter les résultats sans réentraînement

Les résultats publiés sont directement accessibles après clonage :

- [CSV officiel de remise](eval/evaluation_results.csv) : dix épisodes E5d, rendement moyen +8,927 % contre +21,120 % pour le marché.
- [Poids E5d](results/final/dqn.pt), [configuration](results/final/config.json), [empreinte SHA-256](results/final/model_sha256.txt) et [journal d'entraînement](results/final/training.csv).
- [Bilan E19](docs/bilan-e19.md), [figures E19](docs/figures-e19.md), [résultats expérimentaux](results/) et [graphiques](figures/).

### Rejouer l'évaluation officielle sans modifier les livrables

Après installation et préparation des données (étapes 1 et 2 ci-dessous), exécuter :

```bash
uv run python -m src.evaluate_final --official --output-dir reproduction/e5d_official
```

Le script vérifie la configuration et l'empreinte du modèle gelé, charge ses poids sur CPU et utilise l'évaluateur du cours sur les 744 bougies officielles. Il écrit un nouveau CSV dans `reproduction/e5d_official/evaluation_results.csv`, sans écraser le CSV de remise. Le résultat de référence est +8,927 % en moyenne sur dix épisodes ; comparer les valeurs numériques avec le CSV publié, en tenant compte des éventuelles différences numériques entre plateformes. Utiliser un nouveau dossier de sortie pour chaque reproduction.

Pour un contrôle interne V4 sans utiliser le test officiel :

```bash
uv run python -m src.evaluate_final --smoke --output-dir reproduction/e5d_smoke
```

### Périmètre de reproductibilité

Les résultats archivés peuvent être consultés immédiatement. Les analyses compatibles avec les artefacts versionnés peuvent être régénérées sans réentraîner les agents (voir étape 5). Les 1 015 entraînements ne sont pas nécessaires pour rejouer E5d. Certains diagnostics expérimentaux nécessitent les poids locaux non versionnés dans `models/` ou leur réentraînement ; une reproduction intégrale des campagnes n'est donc pas garantie par le seul clonage. Les données sont téléchargées et préparées localement. Ne pas utiliser le test officiel pour sélectionner de nouveaux modèles et ne pas écraser les artefacts gelés.


Toutes les commandes s'exécutent depuis la racine du dépôt exclusivement via **`uv`** (Python `3.12` verrouillé, CPU par défaut ; l'étape 2 télécharge les bougies BTC/USDT depuis l'API publique Spot de Binance sans clé d'authentification).

### 1. Installer l'environnement verrouillé

```bash
uv python install 3.12
uv sync --locked
```

### 2. Préparer les données BTC/USDT et les découpages causaux

```bash
uv run python -m src.prepare_data
uv run python -m src.split_data
uv run python -m src.prepare_momentum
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

## Reproduction de l'ensemble des campagnes scientifiques (B0–E19)

Ce parcours complète le Quickstart. Utiliser un clone de travail distinct du dépôt de remise, conserver l'historique Git complet (nécessaire à E19), préparer les données avec les étapes 1–2 et ne jamais publier de nouvelles sorties à la place des artefacts gelés. Les chemins relatifs ci-dessous fonctionnent aussi sous PowerShell. Les dossiers de sortie doivent être nouveaux.

### A. Reconstituer la synthèse finale à partir des résultats publiés

```bash
uv run python -m studies.synthesis_e19 --output reproduction/e19
```

Cette commande ne nécessite ni poids expérimentaux ni téléchargement des prix : elle relit les CSV/JSON archivés, vérifie les objets Git et régénère sept tables, deux registres et trois figures. Les six autres figures sont référencées dans le [catalogue E19](docs/figures-e19.md). Voir [bilan E19](docs/bilan-e19.md). Le contrôle historique a reproduit les douze sorties à l'octet près ; cela ne garantit pas une identité binaire sur toutes les plateformes.

### B. Baseline, optimisation initiale et robustesse B0–E7

```bash
uv run python -m src.analyze_v4_experiments --output-dir reproduction/b0_e7
uv run python -m src.analyze_robustness --output-dir reproduction/robustness
uv run python -m src.train --help
uv run python -m src.train_final --help
```

Les deux premières commandes régénèrent les synthèses à partir des résultats disponibles. Pour réentraîner, reprendre les configurations, fenêtres, graines et budgets historiques dans [experiments.md](docs/experiments.md), [protocol.md](docs/protocol.md) et [le plan complémentaire](Analyse%20compl%C3%A9mentaire%20plan.md), avec les options de src.train. Le smoke test du Quickstart n'est pas un entraînement scientifique complet. Ne pas utiliser l'option de publication du modèle final.

### C. Analyse complémentaire E8–E11

```bash
uv run python -m src.analyze_per --output-dir reproduction/e8_v4
uv run python -m src.analyze_per_robustness --output-dir reproduction/e8_rob
uv run python -m src.analyze_per_diagnostics --output-dir reproduction/e8_diag
uv run python -m src.plot_per_diagnostics --output-dir reproduction/e8_plots
uv run python -m src.analyze_gamma --scope all --output-dir reproduction/e9_rob
uv run python -m src.analyze_gamma_diagnostics --output-dir reproduction/e9_diag
uv run python -m src.plot_gamma_diagnostics --output-dir reproduction/e9_plots
uv run python -m src.analyze_action_space --scope all --output-dir reproduction/e10_rob
uv run python -m src.analyze_action_space_diagnostics --output-dir reproduction/e10_diag
uv run python -m src.plot_action_space_diagnostics --output-dir reproduction/e10_plots
uv run python -m src.analyze_training_hyperparameters --scope all --output-dir reproduction/e11_rob
uv run python -m src.analyze_training_hyperparameters_diagnostics --output-dir reproduction/e11_diag
uv run python -m src.plot_training_hyperparameters_diagnostics --output-dir reproduction/e11_plots
```

Les diagnostics nécessitent les poids locaux dans models/. Les scripts de graphiques peuvent lire les diagnostics archivés : un dossier de sortie distinct ne signifie pas que les entrées sont automatiquement redirigées vers les nouveaux diagnostics. Consulter [le guide CLI](docs/diagnostics.md#7-guide-complet-des-commandes-cli-de-reproduction) et l'aide de chaque module pour ses entrées.

### D. Features E12 et stratégies d'entraînement E13

Dans une copie de travail isolée, les commandes historiques documentées sont :

```bash
uv run python -m src.prepare_features
uv run python -m src.analyze_feature_engineering --scope all
uv run python -m src.analyze_feature_engineering_diagnostics
uv run python -m src.plot_feature_engineering_diagnostics
uv run python -m src.analyze_training_strategy --scope all
uv run python -m src.analyze_training_strategy_diagnostics
uv run python -m src.plot_training_strategy_diagnostics
uv run python -m src.verify_e13_reproducibility
```

Vérifier l'aide et les destinations avant exécution : certaines commandes historiques utilisent les chemins publiés par défaut. Ne pas forcer leur écrasement. Les rejeux et la vérification E13 exigent les poids expérimentaux locaux. E13i (Best/Last) et E13j (six mois glissants) sont détaillés dans le plan complémentaire ; le générateur initial de certains graphiques comparatifs E13 reste à archiver.

### E. Combinaisons E14, filtres E15 et ensembles E16

Avec les données et poids locaux nécessaires :

```bash
uv run python -c "from studies.combined_audit import audit_e14; print(audit_e14()[1])"
uv run python -m studies.analyze_combined --output reproduction/e14
uv run python -m studies.audit_frozen
```

E14 couvre 384 cellules dont 312 nouveaux entraînements ; E15/E16 exploitent des poids gelés. L'audit E15/E16 vérifie les sources, appariements et critères, mais ne relance pas les campagnes. Voir [bilan E15/E16](docs/bilan-e15-e16.md) et le plan complémentaire pour les configurations et résultats.

### F. Confirmation E14bis et Dueling E17

Les commandes suivantes reproduisent les clôtures à partir des données, cellules et poids locaux :

```bash
uv run python -m studies.close_post_e16 --output reproduction/e14bis
uv run python -m studies.close_dueling_e17 --output reproduction/e17
```

Pour examiner les lanceurs de campagne avant tout réentraînement :

```bash
uv run python -m studies.execute_post_e16 --help
uv run python -m studies.run_dueling_e17 --help
```

Ces lanceurs disposent d'une option --run. Ne l'utiliser que dans une copie dédiée après contrôle des plans, des dépendances et des sorties existantes. Voir [E14bis](docs/bilan-e14bis.md) et [E17](docs/bilan-e17.md). E18 a été différée et n'a pas de résultats à reproduire.

### G. Contrôle final et limites

```bash
uv run pytest -q
uv run ruff check src studies tests
git status --short
```

Le dernier audit scientifique a validé 357 tests. Les résultats publiés, le modèle officiel E5d et la synthèse E19 sont accessibles depuis GitHub ; les 1 015 entraînements et 84,56 millions d'interactions ne sont pas nécessaires pour les consulter. Les poids intermédiaires non versionnés, les données locales et certains outils historiques manquants empêchent de promettre une reproduction intégrale automatique depuis un clone seul. Un réentraînement doit respecter les configurations historiques et peut présenter des écarts numériques selon le matériel. Les commandes ci-dessus constituent un parcours de reproduction et d'audit, pas un lanceur unique de toutes les campagnes. Ne jamais utiliser la fenêtre officielle pour choisir un nouveau modèle.

---

## Carte du dépôt

| Chemin | Rôle |
|---|---|
| [`src/rl_trading/`](src/rl_trading/) | Socle partagé DRY : configuration, I/O atomiques, normalisation causale, statistiques, moteur de diagnostics, graphiques headless, *stress-test* coûts |
| [`src/agents/`](src/agents/) | Implémentations `DQNAgent`, `DoubleDQNAgent`, `PrioritizedDoubleDQNAgent` (PER) et baselines (`BuyAndHold`, `Short`, `Cash`, `Random`, `EMACrossover`, `MomentumSign`) |
| [`src/train.py`](src/train.py) · [`src/train_final.py`](src/train_final.py) | Boucle d'entraînement configurable (historique `B0–E12` + drapeaux RL V2 opt-in) et réentraînement final protégé |
| [`src/trading_env.py`](src/trading_env.py) · [`src/validation.py`](src/validation.py) | Construction causale des fenêtres `V1–V4`, gestion des features et évaluation interne *greedy* |
| [`src/teacher_evaluator.py`](src/teacher_evaluator.py) · [`src/evaluate_final.py`](src/evaluate_final.py) | Évaluateur historique du cours dont les calculs concordent avec le notebook et script vérifiant l'intégrité SHA-256 avant export officiel |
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
| [`docs/experiments.md`](docs/experiments.md) | Synthèse complète des 59 configurations (`B0`, `E1–E13`), robustesse `V1–V4`, E8–E11 et limites statistiques |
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
- Environnement & données : [Gym Trading Env](https://gym-trading-env.readthedocs.io/en/latest/) · Bougies horaires via `GET /api/v3/klines`. [Binance Spot Market, section « Kline/Candlestick data »](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market).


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

## E13 - Training strategy, campagne A (v2.18)

Date : 30 novembre 2026.

Equipe : Charles Scannavino et Jonathan Bouniol.

- 8 nouvelles configurations : E13a-h.
- 96 nouveaux entrainements complets.
- 11 040 000 interactions nouvelles.
- 2 736 096 mises a jour de l'optimiseur.
- 108 modeles compares sur V1-V4.
- 78 948 transitions financieres rejouees.
- 14.9209222 secondes de diagnostic financier.
- Erreur maximale de reconciliation : 0.0.
- 7 CSV de robustesse et 4 CSV financiers.
- 8 figures de robustesse et 10 figures financieres.

### Resultats financiers exacts

| Agent | Return (%) | MDD (%) | Vol. horaire (%) | Fees (USDT) | Turnover | Sharpe | Sortino |
|---|---:|---:|---:|---:|---:|---:|---:|
| E5d | +0.284889 | 10.938322 | 0.372077 | 12.836119 | 141.760782 | 0.002348 | 0.004452 |
| E13g | +0.284889 | 10.938322 | 0.372077 | 12.836119 | 141.760782 | 0.002348 | 0.004452 |
| E13a | -1.141671 | 11.762970 | 0.355247 | 37.904200 | 396.296885 | -0.012670 | -0.010751 |
| E13e | -3.401731 | 15.041988 | 0.489909 | 35.489846 | 352.791347 | -0.008568 | -0.010689 |
| E13c | -3.433674 | 11.201571 | 0.362479 | 15.756441 | 159.319139 | -0.019296 | -0.025081 |
| E13h | -3.713272 | 10.458265 | 0.327599 | 23.839016 | 238.961288 | -0.012187 | -0.015398 |
| E13f | -3.933167 | 14.239078 | 0.444884 | 22.456507 | 233.986015 | -0.008421 | -0.010004 |
| E13b | -4.758346 | 12.192263 | 0.365921 | 24.844207 | 274.514061 | -0.012573 | -0.016529 |
| E13d | -6.141418 | 13.873073 | 0.435100 | 21.057698 | 217.292351 | -0.015950 | -0.020670 |

### Decomposition comptable

| Agent | Holding P&L | Fees | Interest | Net P&L |
|---|---:|---:|---:|---:|
| E5d | 15.722464 | 12.836119 | -0.037453 | 2.848893 |
| E13g | 15.722464 | 12.836119 | -0.037453 | 2.848893 |
| E13a | 26.504500 | 37.904200 | -0.017010 | -11.416710 |
| E13e | 1.556613 | 35.489846 | -0.084074 | -34.017307 |
| E13c | -18.523887 | 15.756441 | -0.056415 | -34.336744 |
| E13h | -13.268516 | 23.839016 | -0.025190 | -37.132723 |
| E13f | -16.762137 | 22.456507 | -0.113030 | -39.331674 |
| E13b | -22.657215 | 24.844207 | -0.082034 | -47.583456 |
| E13d | -40.281866 | 21.057698 | -0.074614 | -61.414177 |

### Rendements exacts par fenetre (%)

| Agent | V1 | V2 | V3 | V4 |
|---|---:|---:|---:|---:|
| E13a | +2.920440 | +11.548481 | -13.033093 | -6.002511 |
| E13b | -11.792935 | -4.804480 | -1.532338 | -0.903629 |
| E13c | +4.001985 | -11.035160 | -3.006561 | -3.694961 |
| E13d | +0.597621 | -15.453517 | -5.843886 | -3.865889 |
| E13e | -0.318731 | -13.570375 | +6.914295 | -6.632112 |
| E13f | +0.628727 | -11.855436 | +0.136234 | -4.642194 |
| E13g | +0.461437 | -3.995670 | +2.606448 | +2.067342 |
| E13h | -6.006265 | -6.395671 | -0.006763 | -2.444390 |
| E5d | +0.461437 | -3.995670 | +2.606448 | +2.067342 |

### Conclusions

- E13g reproduit exactement E5d pour les 12 paires.
- Aucun gain strict de rendement moyen sur E5d.
- L'activite effective du gradient clipping reste inconnue.
- 80 000 interactions : meilleur budget teste.
- E13a produit un holding P&L positif, mais des frais superieurs au gain de detention.
- E13e presente le drawdown et l'exposition absolue moyenne les plus eleves de la campagne E13.
- E13h reduit la volatilite et le drawdown, mais son rendement net moyen reste negatif.
- E13h : Sharpe et Sortino sur 11/12 runs valides (V3 seed44, portefeuille Cash).
- E9d et E10d restent prioritaires pour E14.
- E12d et E11i restent des candidats complementaires.
- E13a peut etre teste secondairement avec un espace d'actions moins couteux.
- La decomposition comptable ne constitue pas un contre-factuel sans frais.

### Etat consolide

- 59 configurations experimentales.
- 583 entrainements complets : 582 experimentaux et 1 officiel.
- 50 000 000 interactions hors smoke tests et reentrainements techniques.
- 313 tests de regression sur le socle integre.
- 159 graphiques.

### Protection du protocole

- Modele officiel E5d : +8.927 %.
- Marche sur le test officiel : +21.12 %.
- Aucun nouvel usage de la periode officielle.
- Artefacts officiels figes au commit 10ce550.
- V1-V4 restent des fenetres de developpement reutilisees.
- Les resultats sont descriptifs, sans preuve de superiorite statistique generale.

### Prochaines etapes

- E13i : selection de checkpoints sur une periode distincte.
- E13j : historique d'entrainement de six mois.
- E13k : historique etendu sous reserve des donnees autorisees.
- E14 : combinaisons controlees des meilleures optimisations.

---

## Complement de synthese E13 - v2.20

Date : 2026-12-01.
Commit scientifique : 854f316.

### Etat cumule du projet

| Indicateur | Valeur |
|---|---:|
| Configurations et protocoles | 61 |
| Entrainements complets | 607 |
| Entrainements exploratoires | 606 |
| Entrainements officiels | 1 |
| Interactions cumulees | 51 920 000 |
| Graphiques | 186 |
| Tests valides | 321 |

### Resultats E13i et E13j

- E13i Best : rendement moyen de -9.198331 %.
- E13i Last : rendement moyen de -6.163329 %.
- Reproductibilite historique E13i : 9/9 poids finaux identiques.
- E13j : historique glissant de six mois.
- E13j : 12 entrainements de 80 000 interactions.
- E13j : rendement moyen de +3.644514 %.
- Gain moyen apparie face a E5d : +3.359625 points.
- Gain median apparie : +3.9789 points.
- Comparaisons gagnantes : 7/12.
- Fenetres ameliorees : 3/4.
- Drawdown moyen : 9.03 %.
- Commissions moyennes : 19.41 USDT.
- Turnover cumule moyen : 181.66.
- Rendement median : +0.1613 %.
- Ecart-type des rendements : 15.2626 %.

### Integrite et validation

- 36/36 empreintes SHA-256 verifiees.
- 26 316 transitions financieres analysees.
- 321 tests valides.
- Ruff, formatage et compilation valides.
- Notebooks exclus des controles Ruff.
- Artefacts officiels inchanges par rapport au commit 10ce550.
- Rendement officiel E5d : +8.927 %.

Les performances exploratoires ne constituent pas des
performances sur le jeu officiel d'evaluation.
### Conclusion scientifique

E13j constitue un candidat prometteur pour les prochaines
experiences. Sa dispersion elevee impose une confirmation
sur davantage de graines.

E5d reste le modele officiel gele.


### Reproductibilite E13

Commande de verification :

```bash
uv run python -m src.verify_e13_reproducibility
```

Verification locale validee le 1er decembre 2026 :

- 36/36 empreintes SHA-256.
- 9/9 egalites exactes des poids finaux.
- 12/12 comparaisons appariees.
- Gain moyen E13j : +3.359625 points.
- Artefacts officiels inchanges.

La verification necessite les poids experimentaux conserves localement dans models/.
Le generateur initial des graphiques comparatifs reste a archiver.
