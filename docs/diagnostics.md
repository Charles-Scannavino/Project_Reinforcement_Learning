# Diagnostics du modèle figé `E5d`, attribution des coûts et guide CLI

Ce document rassemble l'audit complet du **modèle officiel gelé `E5d`** (graine `42`) : artefacts protégés, évaluation officielle, analyse comportementale, réconciliation comptable exacte (`err = 0,0`), anomalie `update_interest` de `gym-trading-env==0.3.5`, sensibilité aux frais, reproductibilité sur clone neuf et catalogue complet des commandes CLI.

---

## 1. Modèle officiel gelé (`E5d`, graine `42`) et artefacts protégés

Sélectionné **avant toute consultation du test officiel** à l'issue de la phase 5B (voir [`docs/experiments.md`](experiments.md)), le modèle `E5d` a été réentraîné sur l'ensemble des `8 760` bougies autorisées (`2025-08-17` → `2026-08-17` exclu) selon la configuration figée dans [`results/final/config.json`](../results/final/config.json) :

- **Architecture & optimisation** : Double DQN issu du **TD n° 3 du cours (DQN / Double DQN)**, `7 -> 128 -> 128 -> 5` (`18 181` paramètres), ReLU, Adam (`lr = 1e-4`), MSE, $\gamma = 0,99$, tampon uniforme `50 000`, *batch* `64`, synchronisation cible toutes les `250` mises à jour, `train_freq = 4`, `learning_starts = 1 000`, $\varepsilon : 1,0 \to 0,10$ sur `40 000` pas, pénalité de turnover nulle (`0,0`), exécution CPU.
- **Budget de réentraînement** : `80 000` interactions (`19 751` mises à jour), soit `9` épisodes complets de `8 759` transitions et `1` épisode partiel de `1 169` transitions, aucune faillite. La récompense cumulée des épisodes complets évolue de `-1,311799` à `-0,560923` et la MSE moyenne passe de `0,000384640` à `0,000035811`.
- **Intégrité cryptographique (6 artefacts figés, jamais modifiés)** :
  - [`results/final/dqn.pt`](../results/final/dqn.pt) : `75 429` octets, SHA-256 `a83a1791aa4244b8d1bbe291243dc65f24bf48e8e655af643559ad5e12cec3a6` (consigné dans [`results/final/model_sha256.txt`](../results/final/model_sha256.txt)).
  - [`results/final/config.json`](../results/final/config.json), [`results/final/training.csv`](../results/final/training.csv), [`results/final/evaluation_smoke.csv`](../results/final/evaluation_smoke.csv).
  - [`eval/evaluation_results.csv`](../eval/evaluation_results.csv) (`10` épisodes, `6` colonnes, `540` octets LF).

---

## 2. Évaluation officielle (`17 août – 17 septembre 2026`) et contrôle V4 *in-sample*

L'évaluation officielle exécute [`src/teacher_evaluator.py`](../src/teacher_evaluator.py) (calculs du notebook vérifiés par comparaison statique) sur `744` bougies (`743` transitions), en politique *greedy* sans apprentissage, avec **position initiale aléatoire** (conformément au notebook, contrairement au Cash fixe des validations internes) et graine d'évaluation `42` fixée avant le test.

### Détail des 10 épisodes officiels ([`eval/evaluation_results.csv`](../eval/evaluation_results.csv))

| Épisode | Position initiale | Portefeuille (%) | Marché (%) | Excès (pts) | Transitions | Changements | Récompense totale |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `+1,0` | `+9,09` | `+21,12` | `-12,03` | `743` | `475` | `0,087046` |
| 2 | `+2,0` | `+9,08` | `+21,12` | `-12,04` | `743` | `475` | `0,086946` |
| 3 | `+0,5` | `+9,10` | `+21,12` | `-12,02` | `743` | `475` | `0,087096` |
| 4 | `+2,0` | `+9,08` | `+21,12` | `-12,04` | `743` | `475` | `0,086946` |
| 5 | `+2,0` | `+9,08` | `+21,12` | `-12,04` | `743` | `475` | `0,086946` |
| **6** | **`0,0`** | **`+7,46`** | `+21,12` | **`-13,66`** | `743` | **`474`** | **`0,071982`** |
| 7 | `+0,5` | `+9,10` | `+21,12` | `-12,02` | `743` | `475` | `0,087096` |
| 8 | `+0,5` | `+9,10` | `+21,12` | `-12,02` | `743` | `475` | `0,087096` |
| 9 | `+0,5` | `+9,10` | `+21,12` | `-12,02` | `743` | `475` | `0,087096` |
| 10 | `+2,0` | `+9,08` | `+21,12` | `-12,04` | `743` | `475` | `0,086946` |
| **Moyenne** | — | **`+8,927`** | **`+21,120`** | **`-12,193`** | `743` | **`474,9`** | **`0,085520`** |

Statistiques complémentaires : médiane `+9,085 %`, écart-type échantillonnal `0,5155 pt`, min `+7,46 %`, max `+9,10 %`, `10/10` positifs, `0/10` au-dessus du marché, `7 430` transitions sans aucune liquidation.

### Synthèse comparative `V4` (*in-sample*) vs période officielle (*out-of-sample*)

| Indicateur (moyenne sur 10 épisodes) | DDQN V4 *(in-sample)* | Marché V4 | DDQN officiel | Marché officiel |
|---|---:|---:|---:|---:|
| Rendement CSV enseignant (%) | `-14,053` | `-1,54` | `+8,927` | `+21,12` |
| Rendement exact non arrondi (%) | `-14,0527` | `-1,5434` | `+8,9294` | `+21,1205` |
| Maximum Drawdown (%) | `14,6179` | `6,4517` | `14,6947` | `7,7078` |
| Volatilité horaire (%) | `0,3610` | `0,2711` | `0,6498` | `0,4483` |
| Sharpe horaire ($r_f = 0$, non annualisé) | `-0,05464` | `-0,00637` | `0,02090` | `0,05977` |
| Sortino horaire ($r_f = 0$, non annualisé) | `-0,07120` | `-0,00892` | `0,03854` | `0,10099` |

*(V4 appartenant aux `8 760` bougies du réentraînement final, le score `-14,05 %` sur V4 est un diagnostic **in-sample** qui met en évidence l'instabilité de la politique réentraînée. Les 10 épisodes d'une période rejouent les mêmes prix.)*

---

## 3. Analyse comportementale : le cycle oscillatoire `-1 <-> +1 / +2`

L'inspection des `14 860` décisions enregistrées dans [`results/analysis/official/`](../results/analysis/official/) et [`results/analysis/V4/`](../results/analysis/V4/) révèle un comportement de **ping-pong haute fréquence** piloté par les deux variables dynamiques de position courante :

| Position cible | V4 (`7 430` déc.) | V4 (%) | Officielle (`7 430` déc.) | Officielle (%) |
|---|---:|---:|---:|---:|
| **Short `-100 %`** | `4 449` | `59,88` | `4 950` | **`66,62`** |
| **Cash `0 %`** | `0` | `0,00` | `0` | **`0,00`** |
| **Long `+50 %`** | `0` | `0,00` | `0` | **`0,00`** |
| **Long `+100 %`** | `1 800` | `24,23` | `1 640` | `22,07` |
| **Long `+200 %`** | `1 181` | `15,90` | `840` | `11,31` |

- **Fréquence de bascule extrême** : `475` changements sur `743` heures dans 9 épisodes officiels sur 10 (`474` dans l'épisode 6, moyenne `474,9` soit `63,92 %` des heures ; `566,1` sur V4 soit `76,19 %`), pour une exposition réelle absolue moyenne de `111,46 %` (`115,84 %` sur V4) et une exposition nette moyenne fortement négative (`-21,90 %`) malgré un marché en hausse de `+21,12 %`.
- **Anatomie du cycle sur l'épisode 1 (`743` décisions)** : l'agent n'utilise jamais `Cash` ni `Long +0,5` et alterne continuellement entre `Short (-1)` et `Long (+1)` (`-1 -> +1` : `164×`, `+1 -> -1` : `162×`) ou `Long (+2)` (`-1 -> +2` : `72×`, `+2 -> -1` : `74×`, soit $\lvert\Delta p\rvert = 3$ à chaque bascule !).
- **Inversion de phase de l'épisode 6 (`+7,46 %` vs `+9,08–9,10 %`)** : sur les 9 épisodes initialisés en position positive (`0,5`, `1,0` ou `2,0`), les 5 premières décisions suivent exactement `[-1, +2, -1, +2, -1]`. Sur l'épisode 6, seule trajectoire initialisée en `Cash (0,0)`, le réseau Q s'amorce en opposition de phase `[+2, -1, +2, -1, +2]`, ce qui explique son retard de `1,62 pt` sur des prix rigoureusement identiques.

---

## 4. Réconciliation comptable exacte (`err = 0,0`) et bug `update_interest`

[`src/analyze_costs.py`](../src/analyze_costs.py) reconstruit de façon déterministe chaque opération de `TargetPortfolio` (`gym-trading-env==0.3.5`) à partir des trajectoires publiées, sans réentraîner ni relancer l'agent. L'identité comptable (avec **commissions en coût positif**) est vérifiée avec une **erreur maximale de réconciliation strictement égale à `0,0`** sur l'ensemble des `14 860` transitions V4 + officielles (ainsi que sur les `236 844` transitions de `E8–E11`) :

$$\Delta V_t = \text{Holding P\&L}_t - \text{Commissions}_t + \text{Intérêts nets}_t$$

| Indicateur moyen par épisode (`USDT` simulés, capital initial `1 000`) | V4 *(in-sample)* | Période officielle |
|---|---:|---:|
| Capital final | `859,4727` | `1 089,2944` |
| **Holding P&L** | `-14,0465` | **`+210,4627`** |
| **Commissions** (`0,01 %` = `1 bps`, coût positif) | `126,4782` (`12,65 %`) | **`121,1651`** (`12,12 %`) |
| **Intérêts nets** (`borrow_interest_rate = 0,0003 %/h`) | `-0,0025` | `-0,0031` |
| Intérêts remboursés mesurés | `0,0000` | `0,0000` |
| **P&L net** (`Holding P&L - Commissions + Intérêts nets`) | `-140,5273` (`-14,05 %`) | **`+89,2944`** (`+8,93 %`) |
| Notionnel brut cumulé | `1 264 782,17` | `1 211 651,31` |
| Turnover cumulé (notionnel / valeur avant trade) | `1 335,44×` | **`1 093,71×`** |
| Erreur maximale de réconciliation | **`0,0`** | **`0,0`** |

**Lecture économique** : sur la fenêtre officielle, les commissions (`121,17 USDT`) absorbent **`57,57 %`** des gains de détention (`+210,46 USDT`) et représentent comptablement **`99,39 %`** de l'écart au marché non arrondi (`+21,1205 %`). Sur V4, elles représentent `90,0 %` de la perte nette (`-140,53 USDT`). Cette décomposition reste comptable le long de la trajectoire exécutée et ne constitue pas une simulation contrefactuelle sans frais.

### Anomalie structurelle de `gym-trading-env==0.3.5` : `update_interest`

L'audit du code source de `TargetPortfolio.update_interest(borrow_interest_rate)` dans `gym-trading-env==0.3.5` montre que la bibliothèque **écrase** (`=`) les passifs d'intérêt à chaque heure par `max(0, -asset) * r` et `max(0, -fiat) * r` au lieu de les **accumuler** (`+=`) :

- Un emprunt détenu pendant `100` heures consécutives ne supporte donc qu'une seule heure d'intérêt au lieu de `100` heures cumulées.
- C'est pourquoi les intérêts nets mesurés sur la période officielle ne valent que **`-0,0031 USDT`** malgré `66,6 %` de temps en Short et `11,3 %` en levier `2×`.
- Pour préserver la fidélité stricte au protocole enseignant, l'évaluateur officiel n'est **pas** modifié ; le correctif cumulatif (`+=`) est implémenté séparément dans l'évaluateur de *stress-test* réaliste [`src/stress_test_costs.py`](../src/stress_test_costs.py).

---

## 5. Sensibilité aux frais (`1 bps` / `5 bps` / `10 bps`) et *stress-test* réaliste

Avec un notionnel brut cumulé de `1 211 651,31 USDT` par épisode (`1 093,71×` de turnover en 31 jours), la rentabilité apparente d'`E5d` (`+8,93 %`) dépend entièrement du tarif préférentiel du simulateur (`1 bps = 0,01 %`).

### Sensibilité comptable linéaire (à trajectoire officielle fixe, sans effet de composition)

| Régime de frais par transaction | Commissions comptables (USDT) | Part du capital initial (%) | Solde comptable net (USDT) | Interprétation |
|---|---:|---:|---:|---|
| `1 bps` (`0,01 %`, simulateur) | `121,17` | `12,12 %` | **`+89,29`** (`+8,93 %`) | Régime exact du livrable officiel |
| `5 bps` (`0,05 %`, VIP / maker-taker) | `605,83` | `60,58 %` | **`-395,37`** (`-39,54 %`) | Stratégie lourdement déficitaire |
| `10 bps` (`0,10 %`, Binance Spot taker) | `1 211,65` | `121,17 %` | **`-1 001,19`** (`-100,12 %`) | Érosion totale / liquidation en rejeu dynamique |

Pour évaluer l'impact **dynamique** (composition du capital, *slippage* d'exécution, intérêts d'emprunt cumulés corrigés `+=` et taux de financement perpétuel crypto `0,01 % / 8 h`), exécutez le module dédié [`src/stress_test_costs.py`](../src/stress_test_costs.py) (voir section 7).

---

## 6. Validation de reproductibilité sur clone neuf (Phase 6E.6)

Une vérification indépendante sur clone vierge (`a321899`) a confirmé :

- Installation propre par `uv sync --locked` (`134` paquets, Python `3.12.16`, PyTorch `2.9.1`, NumPy `2.2.6`, pandas `2.3.3`, Gymnasium `1.2.1`, Gym Trading Env `0.3.5`, Matplotlib `3.10.7`).
- Régénération déterministe et égalité exacte des `6` DataFrames (`8 760×11`, `744×11`, `8 016×11`, `744×11`, `8 016×14`, `744×14`).
- Reproduction exacte des `10` lignes et `6` colonnes d'[`eval/evaluation_results.csv`](../eval/evaluation_results.csv) (`atol=1e-12`, `rtol=1e-9`), empreinte SHA-256 du modèle identique.

---

## 7. Guide complet des commandes CLI de reproduction

Toutes les commandes s'exécutent via **`uv`** depuis la racine du dépôt. Les scripts d'analyse et de graphiques refusent d'écraser les résultats existants : passez `--output-dir <dossier>` (ou `--overwrite` dans un répertoire temporaire) pour exécuter une reproduction propre sans toucher aux artefacts versionnés.

### Données, tests et qualité de code

```bash
uv python install 3.12 && uv sync --locked
uv run python -m src.prepare_data
uv run python -m src.split_data
uv run python -m src.prepare_momentum
uvx ruff check . && uvx ruff format --check .
uv run pytest -q
```

### Entraînement et réentraînement final

```bash
# Entraînement exploratoire standard (ex. DDQN V4)
uv run python -m src.train --algorithm ddqn --run-id demo_smoke_seed42 --steps 1200 --seed 42

# Entraînement avec améliorations RL V2 (opt-in, interdit en mode final_training=True via src.train_final)
uv run python -m src.train --algorithm ddqn --replay per --run-id demo_v2_seed42 --steps 1200 --seed 42 \
  --bootstrap-on-truncation --loss huber --grad-clip 10.0 --layer-norm \
  --per-stratified --per-is-norm batch --output-dir /tmp/demo_v2

# Réentraînement final protégé (ne modifie pas results/final/ sans --publish-final)
uv run python -m src.train_final --help
```

### Évaluation officielle et diagnostics du modèle gelé `E5d`

```bash
# Reproduire l'évaluation officielle dans un répertoire distinct
uv run python -m src.evaluate_final --official --output-dir /tmp/eval_repro

# Diagnostics comportementaux et comptables V4 / officiel
uv run python -m src.analyze_final --period V4 --output-dir /tmp/diag_v4
uv run python -m src.analyze_final --period official --output-dir /tmp/diag_official
uv run python -m src.analyze_costs --period official --output-dir /tmp/costs_official

# Graphiques expérimentaux et coûts
uv run python -m src.plot_experiments --output-dir /tmp/fig_exp
uv run python -m src.plot_costs --output-dir /tmp/fig_costs

# Stress-test réaliste des coûts (paliers 1-15 bps, slippage, intérêts cumulés, funding)
uv run python -m src.stress_test_costs --output-dir /tmp/stress_test
```

### Analyses `B0–E7`, robustesse et campagnes exploratoires `E8–E11`

```bash
# Régénération déterministe B0-E7 (vérifie l'accord < 1e-12 avec les CSV publiés)
uv run python -m src.analyze_v4_experiments --output-dir /tmp/v4_regen

# Robustesse multi-fenêtres (Phase 5B)
uv run python -m src.analyze_robustness --output-dir /tmp/robustness_regen

# E8 — Prioritized Experience Replay
uv run python -m src.analyze_per --output-dir /tmp/e8_v4
uv run python -m src.analyze_per_robustness --output-dir /tmp/e8_rob
uv run python -m src.analyze_per_diagnostics --output-dir /tmp/e8_diag
uv run python -m src.plot_per_diagnostics --output-dir /tmp/e8_plots

# E9 — Discount factor Gamma
uv run python -m src.analyze_gamma --scope all --output-dir /tmp/e9_rob
uv run python -m src.analyze_gamma_diagnostics --output-dir /tmp/e9_diag
uv run python -m src.plot_gamma_diagnostics --output-dir /tmp/e9_plots

# E10 — Espaces d'actions
uv run python -m src.analyze_action_space --scope all --output-dir /tmp/e10_rob
uv run python -m src.analyze_action_space_diagnostics --output-dir /tmp/e10_diag
uv run python -m src.plot_action_space_diagnostics --output-dir /tmp/e10_plots

# E11 — Hyperparamètres d'entraînement
uv run python -m src.analyze_training_hyperparameters --scope all --output-dir /tmp/e11_rob
uv run python -m src.analyze_training_hyperparameters_diagnostics --output-dir /tmp/e11_diag
uv run python -m src.plot_training_hyperparameters_diagnostics --output-dir /tmp/e11_plots
```

> **Note sur les poids intermédiaires** : les scripts `analyze_*_diagnostics` rejouent les modèles entraînés localement sous `models/` (non versionnés dans Git pour garder le dépôt léger). En cas de réentraînement sur une autre plateforme matérielle, ajoutez `--recompute` pour tolérer les écarts flottants inter-plateformes tout en maintenant la réconciliation comptable exacte (`err = 0,0`).


## Diagnostics E12 et integration RL V2

Les 120 modeles E5d/E12 sont rejoues sans reentrainement.
Les quatre CSV financiers historiques ont ete reproduits
sur 87 720 transitions avec les tolerances rtol=1e-10
et atol=1e-8, les colonnes entieres et booleennes exactes.

Les fichiers historiques conservent leurs empreintes.

Scripts E12 :

    uv run python -m src.analyze_feature_engineering --scope all
    uv run python -m src.analyze_feature_engineering_diagnostics
    uv run python -m src.plot_feature_engineering_diagnostics

Ces scripts E12 utilisent leurs dossiers de sortie fixes.
Ils refusent les ecrasements : utiliser une copie isolee
pour regenerer les resultats.

Les poids experimentaux locaux restent necessaires.

Voir [le bilan E12](experiments.md) et
[les diagnostics publies](../results/feature_engineering_diagnostics/).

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

### Commandes E13

```powershell
uv run python -m src.analyze_training_strategy --scope all
uv run python -m src.analyze_training_strategy_diagnostics
uv run python -m src.plot_training_strategy_diagnostics
```

Les poids experimentaux locaux sont necessaires. Regenerer les sorties dans une copie isolee pour eviter tout ecrasement.
