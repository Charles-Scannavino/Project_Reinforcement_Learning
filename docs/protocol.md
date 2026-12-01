# Protocole académique, formulation MDP et pipeline de données

Ce document constitue la **source unique de vérité** pour le cadre académique Albert School, la formulation du processus de décision markovien (*MDP*), le pipeline de données BTC/USDT, les découpages chronologiques et les règles anti-fuite temporelle.

---

## 1. Cadre académique, livrables et barème

- **Cours** : *Deep Reinforcement Learning in Trading Environment* (Albert School · `MSA-DAT07-07`).
- **Référence des consignes** : notebook officiel `Project_Instruction_New_Class.ipynb`, appuyé par les six séances de cours et les sept travaux dirigés.
- **Problématique** : sur une fenêtre temporelle strictement tenue à l'écart de l'entraînement, une modification contrôlée de l'agent améliore-t-elle le rendement du portefeuille après coûts par rapport à la *baseline* initiale, et quels changements comportementaux expliquent le résultat ?

| Critère | Pondération | Attendus |
|---|---:|---|
| **Implémentation** | `25 %` | Choisir et justifier un ou deux algorithmes de DRL étudiés en cours ; implémenter un agent fonctionnel, l'entraîner et établir une *baseline* reproductible. |
| **Optimisation** | `50 %` | Diagnostiquer la *baseline*, formuler des hypothèses ciblées, conduire des expériences systématiques et expliquer les réussites comme les résultats négatifs. |
| **Présentation** | `25 %` | Exposer en **10 minutes maximum** (suivies de questions) les choix algorithmiques, la démarche expérimentale, les résultats et leurs limites. |
| **Bonus classement** | `+10 %` | Attribué aux trois premières équipes selon la performance de l'agent final sur la fenêtre d'évaluation officielle. |

### Livrables et format officiel (`eval/evaluation_results.csv`)

Le livrable de remise comprend le code source reproductible (préparation, entraînement, optimisation, évaluation) et le fichier [`eval/evaluation_results.csv`](../eval/evaluation_results.csv) produit par la fonction `evaluate_agent` du notebook (version gelée dans [`src/teacher_evaluator.py`](../src/teacher_evaluator.py)) sur **10 épisodes** sans limite de pas (`max_steps=None`).

| Colonne (ordre imposé) | Définition |
|---|---|
| `episode` | Indice d'épisode (`1` à `10`). |
| `portfolio_return` | Rendement total du portefeuille sur l'épisode (forme décimale, arrondi à 4 décimales par `gym-trading-env`). |
| `market_return` | Rendement *Buy & Hold* du marché sur la même trajectoire (forme décimale). |
| `excess_return` | Écart `portfolio_return - market_return` (`0,025` équivaut à `+2,5` points de pourcentage). |
| `steps` | Nombre de transitions effectivement exécutées (permet de détecter toute liquidation anticipée). |
| `total_reward` | Somme des récompenses de l'épisode. |

---

## 2. Formulation MDP (`gym-trading-env==0.3.5`)

L'environnement [`TradingEnv`](../src/trading_env.py) modélise un problème de décision séquentiel discret au pas horaire avec capital initial de `1 000 USDT` simulés.

| Composante MDP | Spécification de référence |
|---|---|
| **Espace d'états $\mathcal{S}$** | `7` variables de base (`5` variables de marché causales + `2` variables dynamiques de portefeuille : dernière position cible choisie et position réelle courante). Étendu à `10` variables en `E2` (+ `3` rendements momentum causaux à `6 h`, `24 h` et `168 h`). |
| **Espace d'actions $\mathcal{A}$** | Indice entier $a_t \in \{0, 1, 2, 3, 4\}$ mappé sur `POSITIONS = [-1, 0, 0.5, 1, 2]` : `0` = Short `-100 %`, `1` = Cash `0 %`, `2` = Long `+50 %`, `3` = Long `+100 %`, `4` = Long levier `+200 %`. Des espaces alternatifs de `3`, `5` et `7` actions sont étudiés en `E10`. |
| **Dynamique et coûts** | Frais de transaction proportionnels `trading_fees = 0,0001` (`0,01 %` soit `1 bps` par transaction). Taux d'intérêt d'emprunt `borrow_interest_rate = 0,000003` (`0,0003 %` par heure). Exécution instantanée au prix de clôture courant sans *slippage*. |
| **Récompense $r_t$** | Rendement logarithmique net du portefeuille : $r_t = \ln(V_t / V_{t-1})$ où $V_t$ est la valorisation nette après coûts. En `E6`, une pénalité d'entraînement $-\lambda \lvert p_t - p_{t-1}\rvert$ est ajoutée sans modifier l'évaluation économique. |
| **Fin d'épisode** | `terminated = True` uniquement en cas de faillite ($V_t \le 0$) ; `truncated = True` en fin de fenêtre historique. Dans le protocole historique `B0–E11`, la fin de fenêtre est traitée comme terminale dans le tampon ; le drapeau V2 opt-in `--bootstrap-on-truncation` dissocie `terminated` et `truncated` (voir [`docs/exploratory-roadmap.md`](exploratory-roadmap.md)). |

### Variables causales d'observation

Toutes les variables sont strictement **causales** (calculées uniquement à partir des bougies connues à l'instant $t$, jamais à partir de $t + k$ pour $k > 0$) :

1. **Jeu de base (`feature_set = "base"`, 5 variables marché)** :
   - `feature_close` : variation relative du prix de clôture $(C_t - C_{t-1}) / C_{t-1}$.
   - `feature_open` : $O_t / C_t$.
   - `feature_high` : $H_t / C_t$.
   - `feature_low` : $L_t / C_t$.
   - `feature_volume` : $V_t / \max_{k \in [0, 167]} V_{t-k}$ (maximum glissant sur `168` heures).
2. **Jeu momentum (`feature_set = "momentum"`, +3 variables en `E2`)** :
   - `feature_momentum_6h`, `feature_momentum_24h`, `feature_momentum_168h` : rendements passés $C_t / C_{t-h} - 1$ pour $h \in \{6, 24, 168\}$, calculés avec le préchauffage de 7 jours et **strictement avant** la fenêtre officielle (`src/prepare_momentum.py`).
3. **Jeu normalisé V2 (`feature_set = "normalized"`, opt-in)** :
   - Log-spreads causaux (`log(C_t/C_{t-1})`, `log(O_t/C_t)`, `log(H_t/C_t)`, `log(L_t/C_t)`), volume relatif logarithmique et volatilité réalisée `24 h` / `168 h` (`src/rl_trading/preprocessing.py`), accompagnés d'un normaliseur `CausalObservationNormalizer` ajusté **exclusivement** sur le split d'entraînement.

---

## 3. Pipeline de données OHLCV et découpages chronologiques

Les bougies horaires **BTC/USDT** proviennent de l'API publique Spot de Binance (sans clé d'authentification) via [`src/prepare_data.py`](../src/prepare_data.py). Toutes les bornes sont exprimées en **UTC à `00:00`**, avec borne gauche incluse et borne droite exclue (`[début, fin[`).

| Jeu de données | Début inclus (UTC) | Fin exclue (UTC) | Bougies | Transitions | Rôle |
|---|---|---|---:|---:|---|
| Préchauffage (*warm-up*) | `2025-08-10` | `2025-08-17` | `168` | — | Initialisation des fenêtres glissantes `168 h` |
| **Entraînement autorisé (`train.pkl`)** | `2025-08-17` | `2026-08-17` | `8 760` | `8 759` | Historique complet autorisé (réentraînement final `E5d`) |
| **Test officiel gelé (`evaluation.pkl`)** | `2026-08-17` | `2026-09-17` | `744` | `743` | Fenêtre commune imposée (dernière bougie `2026-09-16 23:00`) |

### Fenêtres internes de validation chronologique (`V1–V4`)

Pour conduire les expériences et évaluer la robustesse sans jamais consulter `evaluation.pkl`, l'année autorisée `train.pkl` est découpée de façon strictement causale en quatre fenêtres expansives ([`src/split_data.py`](../src/split_data.py), [`src/trading_env.py`](../src/trading_env.py)) :

| Fenêtre | Entraînement (depuis `2025-08-17`) | Validation (UTC, fin exclue) | Bougies train | Bougies val. | Transitions val. | Rendement marché |
|---|---|---|---:|---:|---:|---:|
| **V1** | `2025-08-17` → `2026-04-17` | `2026-04-17` → `2026-05-17` | `5 832` | `720` | `719` | `+4,27 %` |
| **V2** | `2025-08-17` → `2026-05-17` | `2026-05-17` → `2026-06-17` | `6 552` | `744` | `743` | `-15,74 %` |
| **V3** | `2025-08-17` → `2026-06-17` | `2026-06-17` → `2026-07-17` | `7 296` | `720` | `719` | `-2,85 %` |
| **V4** *(défaut)* | `2025-08-17` → `2026-07-17` | `2026-07-17` → `2026-08-17` | `8 016` | `744` | `743` | `-1,54 %` |

### Contrôles d'intégrité (`validate_hourly`) et règles anti-fuite

1. **Grille horaire continue** : `9 672` bougies brutes vérifiées sans heure manquante ni doublon ; ordre chronologique strict, valeurs finies, prix strictement positifs, cohérence $L_t \le \min(O_t, C_t) \le \max(O_t, C_t) \le H_t$ et volumes $\ge 0$.
2. **Non-recouvrement garanti** : assertion explicite `df_train.index.max() < df_eval.index.min()` (et identiquement entre chaque sous-ensemble `train` et `validation` de `V1–V4`).
3. **Isolation du test officiel** : `evaluation.pkl` n'est jamais chargé pendant les phases d'entraînement, de recherche d'hyperparamètres (`B0–E7`, `E8–E11`) ni de diagnostic interne. Il est réservé à la mesure unique du modèle gelé `E5d` et à son audit comptable en lecture seule.
4. **Séparation pré-test / post-test** : toute expérience postérieure à la publication d'[`eval/evaluation_results.csv`](../eval/evaluation_results.csv) (`E8–E11` et feuille de route V2) est strictement **exploratoire** et ne sert jamais à réviser ou re-sélectionner le modèle officiel.
5. **Reproductibilité et protection des artefacts** : `results/final/dqn.pt`, `results/final/model_sha256.txt`, `results/final/config.json`, `results/final/training.csv`, `results/final/evaluation_smoke.csv` et `eval/evaluation_results.csv` sont vérifiés par empreinte SHA-256 et protégés contre l'écrasement.

---

## 4. Alignement pédagogique et contraintes techniques figées

### Correspondance avec le cours (6 séances, 7 TD)

| Séance & Supports | Notions clés | Rôle dans le projet |
|---|---|---|
| Séance 1 · TD n° 1 et TD n° 2 | MDP, équation de Bellman, Q-learning / SARSA tabulaire, exploration $\varepsilon$-greedy | Formulation de `TradingEnv`, distinction entre exploration d'entraînement et politique *greedy* en validation. |
| **Séance 2 · TD n° 3 du cours (DQN / Double DQN)** | DQN (*replay buffer*, réseau cible), Double DQN (découplage sélection/évaluation), PER | **Socle principal implémenté** (`B0` DQN, `E1–E11` Double DQN & PER). |
| Séance 3 · TD n° 4 | REINFORCE (gradient de politique Monte Carlo) | Extension exploratoire possible (Phase 9). |
| Séance 4 · TD n° 5 | A2C (Acteur-Critique, avantage, GAE, entropie) | Extension exploratoire possible (Phase 9). |
| Séance 5 · TD n° 6 | PPO discret (ratio de probabilité borné) | Extension exploratoire possible (Phase 9). |
| Séance 6 · TD n° 7 | RL hors ligne (*Behavioral Cloning*, IQL, CQL) | Extension exploratoire requérant un dataset figé de transitions (Phase 9). |

### Dépendances et composants verrouillés

L'environnement est géré exclusivement avec **`uv`** ([`pyproject.toml`](../pyproject.toml), [`uv.lock`](../uv.lock), `.python-version`) :

- **Python** : `3.12` (`>=3.12,<3.13`).
- **Bibliothèques figées du notebook** : `gym-trading-env==0.3.5`, `gymnasium==1.2.1`, `numpy==2.2.6`, `pandas==2.3.3`, `matplotlib==3.10.7`, `certifi==2025.10.5`, `pyecharts==2.0.9` *(requis par `gym-trading-env` lorsque `render=True` dans l'évaluateur du cours)*.
- **Deep Learning & qualité** : `torch==2.9.1`, `pytest`, `ruff`.
- **Évaluateur enseignant** : la fonction `evaluate_agent` de [`src/teacher_evaluator.py`](../src/teacher_evaluator.py) reprend les calculs du notebook. Les deux affectations de `info` y utilisent le nom `_info`, sans lecture ultérieure. Après normalisation de ces deux noms, les arbres syntaxiques sont identiques. Les diagnostics avancés et *stress-tests* résident dans des modules distincts.
