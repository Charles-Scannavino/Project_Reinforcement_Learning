# Feuille de route exploratoire : RL V2, `E12–E14` et Phase 9

Ce document définit le programme de recherche post-test : les **améliorations RL V2** déjà intégrées en mode opt-in dans le socle [`src/rl_trading/`](../src/rl_trading/), les campagnes DDQN planifiées (**`E12–E14`**) et les extensions vers les autres algorithmes du cours (**Phase 9**).

---

## 1. Principe de séparation scientifique

Le modèle officiel **`E5d`** (graine `42`) et le livrable [`eval/evaluation_results.csv`](../eval/evaluation_results.csv) restent **définitivement figés**. Tous les travaux décrits ici sont **strictement exploratoires** :

- Aucun entraînement ne consulte `evaluation.pkl`.
- Les drapeaux RL V2 sont **inactifs par défaut** dans [`src/train.py`](../src/train.py) (garantissant une compatibilité bit-à-bit avec `B0–E11`) et **explicitement interdits** lorsque `final_training=True`.
- Toute comparaison future repose sur des fenêtres chronologiques internes, avec protocole et critères figés avant exécution.

---

## 2. Améliorations RL V2 intégrées au socle (mode opt-in)

Les diagnostics de `E5d` et des phases `E8–E11` (oscillation `-1 <-> +2`, biais de troncature, effondrement des poids IS en PER, absence de significativité statistique et limites de `gym-trading-env==0.3.5`) ont motivé cinq améliorations d'ingénierie RL, désormais prêtes pour les campagnes `E12–E14` :

| Axe | Implémentation | Problème résolu |
|---|---|---|
| **1. Prétraitement & normalisation causale** | `compute_log_spread_features` & `CausalObservationNormalizer` (`src/rl_trading/preprocessing.py`, `--feature-set normalized`, `normalize_obs=True`) | Remplace les ratios bruts non centrés par des log-spreads stationnaires et une standardisation ajustée **strictement sur le train** (clipping `[-5, 5]`, zéro fuite temporelle). |
| **2. Troncature finie (`terminated` vs `truncated`)** | `--bootstrap-on-truncation` dans `src/train.py` | Stocke `done = float(terminated)` au lieu de `float(terminated or truncated)` : évite de couper artificiellement la valeur future $Q(s', a^*)$ en fin de fenêtre calendaire (seule une faillite reste terminale). |
| **3. PER corrigé (Schaul et al., 2015)** | `--per-stratified`, `--per-is-norm batch`, `--per-dynamic-max-priority`, `--per-epsilon` (`src/agents/per.py`) | Introduit l'échantillonnage stratifié par segments, la normalisation des poids IS par le maximum du mini-batch (corrigeant l'écrasement des gradients sous normalisation globale) et un arbre de priorité maximale dynamique (évitant une borne figée à `1,0`). |
| **4. Stabilisation de l'apprentissage** | `--loss huber`, `--huber-delta`, `--grad-clip`, `--layer-norm`, `--initial-position random`, `--reward-mode risk_adjusted`, `--reward-scale`, `--ruin-penalty`, `--eval-freq` | Limite l'influence des chocs extrêmes BTC/USDT (Huber + *gradient clipping*), stabilise l'échelle des activations (`LayerNorm`), aligne l'initialisation train/test (`initial_position=random`) et sauvegarde périodiquement le meilleur checkpoint (`best_dqn.pt`). |
| **5. Évaluation statistique & coûts réalistes** | `src/rl_trading/stats.py`, [`src/stress_test_costs.py`](../src/stress_test_costs.py), `EMACrossoverAgent` & `MomentumSignAgent` (`src/agents/baselines.py`) | Ajoute Sharpe/Sortino annualisés (`8 760 h/an`), Calmar, test apparié de Wilcoxon, intervalles de confiance par bootstrap par blocs (`24 h`), correction de Holm-Bonferroni, *Deflated Sharpe Ratio*, *stress-test* frais/slippage/intérêts cumulés (`+=`)/funding (`0,01 % / 8 h`) et deux baselines quantitatives causales. |

---

## 3. Extensions DDQN planifiées (`E12–E14`)

Les familles `E8` (PER), `E9` (Gamma), `E10` (espaces d'actions) et `E11` (hyperparamètres d'entraînement) sont terminées expérimentalement (voir [`docs/experiments.md`](experiments.md)). Trois chantiers prioritaires leur succèdent :

### `E12` — *Feature engineering* causal et normalisation

- **Objectif** : évaluer si une représentation d'état stationnaire et enrichie surpasse le jeu de base (`E5d`) et le momentum brut (`E2`), qui avait sous-performé `E1` de `-2,00 pts`.
- **Variables candidates** (strictement causales avec *warm-up* vérifié) : log-spreads OHLC (`compute_log_spread_features`), volatilité réalisée `24 h` et `168 h`, moyennes mobiles exponentielles / MACD, RSI causal, ratios de volume logarithmiques et retards courts.
- **Protocole** : comparaison contrôlée face à `E5d` et `E2`, avec normalisation ajustée sur chaque fenêtre d'entraînement interne (`CausalObservationNormalizer`), vérification explicite des dimensions d'entrée et tests anti-fuite temporelle.

### `E13` — Régime d'entraînement, horizon et troncature

- **Objectif** : tester les leviers structurels d'apprentissage non couverts par `E1–E11`.
- **Facteurs isolés** :
  - Correction de troncature (`--bootstrap-on-truncation`) en veillant à ne jamais utiliser l'observation du `reset()` comme état suivant de la dernière transition.
  - Position initiale aléatoire à l'entraînement (`--initial-position random`) pour éliminer l'inversion de phase observée sur l'épisode 6 du test officiel.
  - Budgets d'interactions étendus (`40k`, `160k`, `320k`) avec *checkpointing* périodique (`--eval-freq`) et stabilisation (`--loss huber`, `--grad-clip`, `--layer-norm`).
  - Profondeur d'historique (`6 mois` vs `1 an` vs `2 ans` si des bougies antérieures Binance sont téléchargées sans toucher à la période officielle).

### `E14` — Combinaison ciblée et validation *walk-forward* multi-régimes ($n \ge 10$ graines)

- **Candidats à combiner** :
  - `E9d` ($\gamma = 0,995$ : meilleur rendement moyen `+1,58 %`),
  - `E10d` (`7` positions sans levier `[-1, -0.5, 0, 0.25, 0.5, 0.75, 1]` : MDD `-42,3 %`, commissions `-49,8 %`),
  - `E11i` (`target_update = 1 000` : commissions `-65,8 %`, turnover `-69,1 %`),
  - Meilleure représentation causale `E12` et stabilisateurs RL V2 (`E13`).
- **Protocole statistique exigeant** :
  - Validation *walk-forward* couvrant plusieurs régimes (haussier, baissier, latéral, haute volatilité) sans réutilisation de fenêtres déjà sélectionnées.
  - Minimum **$n \ge 10$ graines aléatoires** par configuration.
  - Décision appuyée par tests appariés de Wilcoxon, intervalles de confiance bootstrap par blocs, correction de Holm-Bonferroni, *Deflated Sharpe Ratio* et passage obligatoire au *stress-test* de coûts réalistes (`5 bps` et `10 bps` + funding).
  - Comparaison systématique aux baselines quantitatives causales (`EMACrossoverAgent`, `MomentumSignAgent`) en plus de `Buy & Hold`, `Short` et `Cash`.

---

## 4. Phase 9 — Autres algorithmes du cours (extensions exploratoires)

L'énoncé évalué requiert un ou deux algorithmes du cours ; ces extensions constituent un banc de comparaison pédagogique optionnel :

| Travaux dirigés | Algorithme | Points d'attention spécifiques au trading horaire |
|---|---|---|
| **TD n° 1 et TD n° 2** | Q-learning et SARSA tabulaires + Q-network nu (ablation sans *replay* ni cible) | Discrétisation des états par quantiles calibrés **exclusivement sur le train** ; permet d'isoler l'apport réel du *replay buffer* et du réseau cible. |
| **TD n° 4** | REINFORCE (Monte Carlo) | Forte variance des retours sur épisodes longs (`> 700` pas) ; prévoir une *baseline* de réduction de variance et comparer le coût d'échantillonnage *on-policy*. |
| **TD n° 5** | A2C (Acteur-Critique, GAE, entropie) | Politique stochastique sur les positions discrètes ; régularisation d'entropie pour éviter l'effondrement prématuré vers une position constante. |
| **TD n° 6** | PPO discret (objectif *clipped*, GAE) | Mises à jour sur *rollouts* frais avec plusieurs *epochs* ; adapter la comparaison de budget entre *on-policy* et *off-policy*. |
| **TD n° 7** | RL hors ligne (*Behavioral Cloning*, IQL, CQL) | Les bougies OHLCV seules ne forment **pas** un dataset *offline RL*. Nécessite un jeu figé de transitions $(s, a, r, s')$ collecté uniquement sur le train avec une politique comportementale connue (sans oracle futur), même dataset et même budget d'updates pour BC, IQL et CQL, et contrôle de couverture des actions. |


## Etat actualise apres E12

E12 est terminee experimentalement :

- 9 nouvelles configurations, 108 entrainements complets.
- 120 modeles compares, 87 720 transitions.
- E12d est la seule variante E12 a depasser E5d en rendement moyen.
- E12d : +1.295719%, commissions 52.908760 USDT.
- E9d et E10d restent prioritaires pour les combinaisons E14.
- La normalisation RL V2 reste un axe exploratoire distinct.

Prochain chantier : E13, protocole d'apprentissage et stabilisation.

Les options RL V2 doivent etre activees individuellement
pour les comparaisons controlees. La reference E5d conserve
ses hyperparametres historiques, dont epsilon_min=0.10.

Les checkpoints doivent etre selectionnes sur une periode
distincte de leur evaluation. Toute extension historique
necessite un audit des donnees autorisees.

Les artefacts officiels restent figes.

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
