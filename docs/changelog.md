# Journal des versions et jalons Git (`v1.0` → `v2.16`)

Ce document trace l'historique chronologique du projet, ses commits majeurs, l'évolution du cumul expérimental et les incidents techniques résolus. Les tableaux détaillés de résultats et d'attribution des coûts sont centralisés dans [`docs/experiments.md`](experiments.md) et [`docs/diagnostics.md`](diagnostics.md).

---

## 1. Chronologie des versions et jalons

| Version | Date | Phase / Jalon | Commits clés | Cumul (configs / runs / interactions / tests / figures) | Synthèse |
|---|---|---|---|---|---|
| **v1.0** | 27 nov. 2026 | Phase 1 — Cadrage | `dda3f1e`, `7d658a2`, `3373af9` | `0` / `0` / `0` / `0` / `0` | Analyse du notebook `Project_Instruction_New_Class.ipynb`, des 6 séances et des 7 TD ; protocole anti-fuite et choix du **TD n° 3 du cours (DQN / Double DQN)**. |
| **v1.1** | 27 nov. 2026 | Phase 2 — Données & env. | `78eac03`, `3dda73b` | `0` / `0` / `0` / `10` / `0` | Environnement `uv` verrouillé (Python 3.12), téléchargement Binance (`9 672` bougies), 5 variables causales, splits `train_inner` / `validation`, 10 tests Pytest et Ruff conformes. |
| **v1.2** | 27 nov. 2026 | Phase 3 — Baseline DQN | `c4cbd5e` | `1` / `0` / `0` / `15` / `0` | Implémentation de `DQNAgent`, `ReplayBuffer`, baselines (`BuyAndHold`, `Cash`, `Random`) et validation du *smoke test* `B0` (`1 200` pas). |
| **v1.3** | 27 nov. 2026 | Phase 4 — Entraînement `B0` | `422284b` | `1` / `3` / `0,24 M` / `15` / `0` | Publication des 3 graines `B0` sur V4 (`-1,65 %` moyen, forte sensibilité aux graines). |
| **v2.0** | 27 nov. 2026 | Phase 5A — `E1` Double DQN | `1c2e7ce` | `2` / `6` / `0,48 M` / `16` / `0` | Ajout de `DoubleDQNAgent` (`+1,93 %` sur V4, `+3,59 pts` vs `B0`). |
| **v2.1** | 27 nov. 2026 | Phase 5A — `E2` Momentum | `36af89c` | `3` / `9` / `0,72 M` / `20` / `0` | Ajout de `src/prepare_momentum.py` (`6/24/168 h`), `ShortAgent` ; résultat négatif conservé (`-0,06 %`). |
| **v2.2** | 27 nov. 2026 | Phase 5A — `E3` Learning rate | `127ebee` | `7` / `21` / `1,68 M` / `20` / `0` | Balayage `--lr` (`1e-5` à `1e-3`) ; `E1` conservée en moyenne, `E3c` (`5e-4`) retenue en faible dispersion. |
| **v2.3** | 27 nov. 2026 | Phase 5A — `E4` Architecture | `409e46e` | `10` / `30` / `2,40 M` / `24` / `0` | Balayage `--hidden-size` (`32/64/256`) ; la largeur `128` (`18 181` param.) reste meilleure. |
| **v2.4** | 27 nov. 2026 | Phase 5A — `E5` Exploration | `7a38f75` | `14` / `42` / `3,36 M` / `30` / `0` | Balayage $\varepsilon_{\min}$ et durée de décroissance ; `E5d` ($\varepsilon_{\min}=0,10$) prend la tête (`+2,06 %`). |
| **v2.5** | 27 nov. 2026 | Phase 5A — `E6` & `E7` | `17ef004`, `0b899d9`, `5a1e969` | `19` / `57` / `4,56 M` / `37` / `0` | Pénalité de variation (`E6a–d`, non retenue) et combinaison `E7` (`LR 5e-4` + $\varepsilon_{\min}=0,10$, interaction `-1,60 pt`). |
| **v2.6** | 28 nov. 2026 | Phase 5B — Robustesse `V1–V4` | `1a8b29c`, PR #3 (`d759948`) | `19` / `102` / `8,16 M` / `44` / `0` | Ajout de `--window V1..V4` et `analyze_robustness.py` ; `45` nouveaux entraînements ; sélection pré-test d'`E5d` (`+0,28 %` sur `V1–V4`). |
| **v2.7** | 28 nov. 2026 | Phase 6 — Modèle figé & test officiel | `de8de2b`, `cb1f788`, `61e0657`, `eb7836f`, PR #4 (`10ce550`) | `19` / `103` / `8,24 M` / `52` / `0` | Gel du protocole `E5d` (graine `42`), réentraînement sur `8 760` bougies, extraction de `evaluate_agent` dans `teacher_evaluator.py` avec renommage local de `info` en `_info`, publication d'[`eval/evaluation_results.csv`](../eval/evaluation_results.csv) (`+8,93 %` vs `+21,12 %` marché). |
| **v2.8** | 28 nov. 2026 | Phase 6E — Diagnostics V4 & officiel | `6ee3ac6`, `5edf754`, `0b96f40`, PR #5 (`c952217`) | `19` / `103` / `8,24 M` / `58` / `18` | Ajout de `analyze_final.py` et `plot_experiments.py` ; mise en évidence du cycle oscillatoire `-1 <-> +1/+2` et de `0 %` Cash. |
| **v2.9** | 29 nov. 2026 | Phase 6E.5 — Attribution des coûts | `adfd75b`, `f39020e`, PR #6 (`a321899`) | `19` / `103` / `8,24 M` / `65` / `22` | Ajout de `analyze_costs.py` et `plot_costs.py` ; réconciliation exacte (`err = 0,0`) sur `14 860` transitions ; identification du bug `update_interest` et des `121,17 USDT` de commissions officielles. |
| **v2.10–v2.12.1** | 29 nov. 2026 | Phase 6E.6 & `E8` (PER) | `4dc1bd7`, `921b2a5`, `dbec037`, `2fa0d73` | `23` / `151` / `12,08 M` / `72` / `40` | Reproductibilité validée sur clone neuf ; implémentation de `src/agents/per.py` ; `48` entraînements `E8u/a/b/c` sur `V1–V4` et diagnostics (`43 860` transitions) ; PER non retenu. |
| **v2.12.2–v2.13** | 29 nov. 2026 | `E9` — Discount factor $\gamma$ | `37fa58b`, `c04b2cb`, `92542e7` | `27` / `199` / `15,92 M` / `87` / `59` | Ajout de `--gamma` ; `48` entraînements `E9a–d` sur `V1–V4` ; `E9d` ($\gamma=0,995$) atteint `+1,58 %` en moyenne (candidat exploratoire prioritaire). |
| **v2.14** | 29 nov. 2026 | `E10` — Espaces d'actions | `55dce2e`, `588a00c`, `c28a4cf` | `31` / `247` / `19,76 M` / `122` / `82` | Ajout d'espaces d'actions configurables (`E10a–d`, `48` entraînements) ; `E10d` (`7` positions sans levier) atteint `+1,31 %`, MDD `6,31 %`, commissions `-49,8 %`. |
| **v2.15** | 29 nov. 2026 | `E11` — Hyperparamètres | `7ba5ec0`, `686e001`, `0482a3f` | `42` / `379` / `30,32 M` / `172` / `109` | Ajout de `buffer_size`, `batch_size`, `target_update_freq`, `train_freq` (`132` entraînements, `105 264` transitions) ; `E5d` reste en tête en rendement, `E11i` (`target_update=1000`) réduit les commissions de `65,8 %`. |
| **v2.16** | 30 nov. 2026 | Ingénierie DRY, RL V2 & Documentation SSOT | *(refonte courante)* | `42` / `379` / `30,32 M` / suite hermétique / `109` | Socle partagé [`src/rl_trading/`](../src/rl_trading/), améliorations RL V2 opt-in, régénérateur `analyze_v4_experiments.py`, `stress_test_costs.py`, tests hermétiques hors-ligne (`@pytest.mark.data`), refonte du `README.md` et déduplication complète vers `docs/*.md`. |

---

## 2. Registre des incidents techniques et corrections

| Phase | Incident ou anomalie détectée | Correction et vérification | Statut |
|---|---|---|---|
| Phase 2 | Alertes Ruff `I001` (ordre des imports) et `RUF059` (variable inutilisée) dans `tests/test_trading_env.py`. | Correction des imports et renommage de la variable ; Ruff et 10 tests validés (`3dda73b`). | Résolu |
| Phase 5A (`E6`) | Contrôle de non-régression `E6` face à `E1` : `ShortAgent` n'existait pas encore dans les CSV `E1`. | Comparaison des 4 agents communs et vérification séparée de `Short` ; contrôle $\lambda = 0$ identique. | Résolu |
| Phase 5B | Risque de régression sur les expériences historiques `V4` lors de l'introduction de `--window V1..V4` et biais de répétition des baselines. | Conservation de `V4` par défaut, `7` tests de dates/intégrité, déduplication stricte des références sur `108` lignes (`1a8b29c`). | Résolu |
| Phase 6C | Test `evaluate_agent` limité à `20` transitions : `TradingEnv` ne construit `results_metrics` qu'en fin d'épisode. | Adaptation du test à 2 épisodes complets sans modifier `evaluate_agent` (`61e0657`). | Résolu |
| Phase 6E.5 | Échec initial `No module named src.plot_costs` lors de la génération des graphiques de coûts. | Création, formatage et publication de `src/plot_costs.py` et des 4 PNG (`f39020e`). | Résolu |
| Phase 6E.5 | Bug `TargetPortfolio.update_interest()` dans `gym-trading-env==0.3.5` (écrasement `=` au lieu d'accumulation `+=`). | Documenté sans altérer l'évaluateur enseignant ; corrigé dans l'évaluateur réaliste séparé `src/stress_test_costs.py`. | Contourné & documenté |
| `v2.12.1` → `v2.16` | Micro-coquille d'arrondi sur la part `E8b Long +2` et absence de colonne explicite pour les runs `100 %` Cash (`NaN` sur `E9d`, `E10a`, `E11g/h/k`). | Corrigé à `12,90 %` (`12,9047 %` dans `results/per_diagnostics/run_summary.csv`) dans [`docs/experiments.md`](experiments.md) ; ajout des colonnes `n_valid_sharpe` / `n_valid_sortino` dans le socle DRY et divulgation systématique (`n = 11/12`). | Résolu |
| `v2.15` → `v2.16` | Duplication de `~367 Ko` sur 4 fichiers Markdown racine (`README.md`, `AVANCEMENT.md`, `CONTEXT.md`, `Analyse complémentaire plan.md`) et échec de 20 tests sur clone neuf sans `data/processed/*.pkl`. | Consolidation SSOT dans `README.md` + 5 fichiers `docs/*.md`, suppression des 3 doublons racine, tests hermétiques hors-ligne et marqueur `@pytest.mark.data`. | Résolu |


## E12 et integration RL V2 - v2.17

- 30 novembre 2026 : implementation E12 (`5c3085b`).
- Publication V4 (`562c08f`).
- Publication complete E12 (`d1fb5c8`).
- Reconciliation avec la PR #7 (`a2d9ab6`).
- 6 conflits de fusion resolus par integration controlee.
- 8 erreurs Ruff corrigees.
- 313 tests reussis sur les donnees locales.
- Rejeu financier des 120 modeles : 16.8475801 secondes.
- 87 720 transitions et 4 CSV reproduits.
- Historique documentaire disponible dans `d1fb5c8`.

Cumul : 51 configurations, 487 entrainements complets,
38 960 000 interactions hors smoke tests et 134 graphiques.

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
