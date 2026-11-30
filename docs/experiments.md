# Synthèse scientifique des expériences (`B0`, `E1–E11`)

Ce document est la **source unique de vérité** pour l'ensemble des **42 configurations expérimentales** conduites sur les fenêtres internes `V1–V4` (**379 entraînements complets** dont `378` expérimentaux et `1` réentraînement final, soit **`30,32 M` d'interactions** hors *smoke tests*, et **109 graphiques**).

---

## 1. Protocole expérimental commun et conventions

Sauf paramètre explicitement varié dans l'expérience étudiée, chaque entraînement respecte le protocole contrôlé suivant :

- **Algorithme de contrôle (`E1` / `E5d`)** : Double DQN issu du **TD n° 3 du cours (DQN / Double DQN)**, réseau `7 -> 128 -> 128 -> 5` (`18 181` paramètres), activation ReLU, optimiseur Adam (`lr = 1e-4`), perte MSE, $\gamma = 0,99$, tampon circulaire uniforme de `50 000` transitions, *batch* `64`, synchronisation du réseau cible toutes les `250` mises à jour, apprentissage toutes les `4` interactions après `1 000` pas de préremplissage.
- **Exploration** : décroissance linéaire de $\varepsilon = 1,0$ vers $\varepsilon_{\min} = 0,05$ (`B0–E4`, `E6`) ou $\varepsilon_{\min} = 0,10$ (`E5d`, `E8–E11`) sur `40 000` pas après préremplissage.
- **Budget et graines** : `80 000` interactions par entraînement (`19 751` mises à jour par défaut), exécutés sur CPU avec les trois graines `42`, `43` et `44`.
- **Validation interne** : politique *greedy* ($\varepsilon = 0$), position initiale nulle (`Cash`), `719` transitions sur `V1`/`V3` et `743` transitions sur `V2`/`V4`, sans accès à `evaluation.pkl`.
- **Convention comptable unifiée** : capital initial `1 000 USDT` ; les **commissions sont toujours exprimées en coût positif (USDT)** dans tous les tableaux, de sorte que :

$$\text{P\&L net} = \text{Holding P\&L} - \text{Commissions} + \text{Intérêts nets}$$

- **Ratios ajustés du risque** : les ratios de Sharpe et Sortino des diagnostics `E8–E11` sont **horaires, non annualisés**, à taux sans risque nul ($r_f = 0$). Lorsqu'un run reste intégralement en Cash (volatilité horaire nulle), son ratio est indéfini (`NaN`) et le nombre de runs valides (`n_valid_sharpe` / `n_valid_sortino`) est explicitement divulgué.

---

## 2. Sélection initiale sur V4 (`B0` et `E1–E7` — 19 configurations, 57 entraînements)

Fenêtre `V4` (`17 juillet – 17 août 2026`, `743` transitions ; marché `-1,54 %`, Buy & Hold `-1,55 %`, Cash `0,00 %`, Short `+1,53 %`, Random `-13,41 %`). Moyennes arithmétiques et écarts-types échantillonnaux ($n-1$) sur les 3 graines `42/43/44`. Source : [`results/B0_E1_E2_E3_E4_E5_E6_E7_summary.csv`](../results/B0_E1_E2_E3_E4_E5_E6_E7_summary.csv), régénérable via `src/analyze_v4_experiments.py`.

| Config. | Facteur étudié (vs `E1` sauf `B0`) | Graine 42 (%) | Graine 43 (%) | Graine 44 (%) | Moyenne (%) | Écart-type (pts) | Chang. moy. |
|---|---|---:|---:|---:|---:|---:|---:|
| **B0** | DQN uniforme (baseline) | `-4,94` | `+1,53` | `-1,55` | `-1,6533` | `3,2362` | `135,67` |
| **E1** | Double DQN (référence `E2–E7`) | `-3,71` | `+1,53` | `+7,98` | `+1,9333` | `5,8554` | `25,00` |
| **E2** | Momentum causal `6/24/168 h` (`10` entrées) | `-4,24` | `-1,55` | `+5,60` | `-0,0633` | `5,0857` | `28,33` |
| **E3a** | Learning rate `1e-5` | `-8,91` | `-5,51` | `-7,28` | `-7,2333` | `1,7005` | `351,00` |
| **E3b** | Learning rate `5e-5` | `-3,11` | `-1,55` | `-7,71` | `-4,1233` | `3,2026` | `247,33` |
| **E3c** | Learning rate `5e-4` | `-0,78` | `+2,07` | `+1,53` | `+0,9400` | `1,5138` | `8,00` |
| **E3d** | Learning rate `1e-3` | `-1,55` | `+1,53` | `+1,53` | `+0,5033` | `1,7782` | `1,00` |
| **E4a** | Largeur `32` (`1 477` param.) | `-3,44` | `-14,93` | `-1,58` | `-6,6500` | `7,2307` | `122,00` |
| **E4b** | Largeur `64` (`4 997` param.) | `-5,01` | `+0,38` | `-1,57` | `-2,0667` | `2,7291` | `244,67` |
| **E4c** | Largeur `256` (`69 125` param.) | `-16,06` | `-0,78` | `-2,81` | `-6,5500` | `8,2982` | `273,67` |
| **E5a** | Décroissance $\varepsilon$ `20 000` / min `0,05` | `-4,49` | `+1,73` | `-3,88` | `-2,2133` | `3,4286` | `36,33` |
| **E5b** | Décroissance $\varepsilon$ `60 000` / min `0,05` | `-19,94` | `-1,55` | `-15,14` | `-12,2100` | `9,5387` | `494,00` |
| **E5c** | Décroissance $\varepsilon$ `40 000` / min `0,01` | `-9,03` | `-0,78` | `-4,69` | `-4,8333` | `4,1269` | `35,67` |
| **E5d** | Décroissance $\varepsilon$ `40 000` / min `0,10` | `+4,38` | `-3,25` | `+5,06` | **`+2,0633`** | `4,6140` | `53,67` |
| **E6a** | Pénalité variation $\lambda = 0,0001$ | `-3,10` | `-2,57` | `+0,84` | `-1,6100` | `2,1382` | `14,67` |
| **E6b** | Pénalité variation $\lambda = 0,0005$ | `+0,08` | `-5,79` | `+1,53` | `-1,3933` | `3,8760` | `15,33` |
| **E6c** | Pénalité variation $\lambda = 0,001$ | `-3,51` | `-0,17` | `-1,55` | `-1,7433` | `1,6784` | `4,33` |
| **E6d** | Pénalité variation $\lambda = 0,005$ | `0,00` | `0,00` | `-0,93` | `-0,3100` | `0,5369` | `0,33` |
| **E7** | Combinaison `LR 5e-4` + $\varepsilon_{\min} = 0,10$ | `0,00` | `+1,53` | `-3,11` | `-0,5267` | `2,3644` | `0,67` |

### Enseignements clés des phases 4 et 5A

- **`B0 -> E1` (Double DQN)** : gain moyen `+3,5867 pts` sur `V4` et réduction de `81,6 %` des changements d'action (`135,67 -> 25`), mais dispersion accrue (`3,24 -> 5,86 pts`).
- **`E2` (Momentum causal)** : sous-performe `E1` sur les 3 graines (`-1,9967 pt`) ; l'ajout de trois horizons bruts ne garantit pas de meilleures décisions.
- **`E3` (Learning rate)** : les taux faibles (`1e-5`, `5e-5`) génèrent un sur-trading massif (`247–351` changements) et des pertes lourdes ; `E3c` (`5e-4`) réduit fortement la dispersion (`1,51 pt`) sans dépasser `E1`.
- **`E4` (Architecture)** : la largeur `128` (`18 181` paramètres) domine `32`, `64` et `256` (`-4,00` à `-8,58 pts` vs `E1`).
- **`E5` (Exploration)** : `E5d` ($\varepsilon_{\min} = 0,10$) obtient la meilleure moyenne `V4` (`+2,0633 %`), tandis qu'une décroissance trop lente (`E5b`, `60 000`) provoque la pire performance (`-12,21 %`, `494` changements).
- **`E6` (Pénalité de récompense)** : réduit mécaniquement les changements d'action mais dégrade le rendement moyen sur toutes les valeurs ; à $\lambda = 0,005$ (`E6d`), deux graines se figent en Cash (pénalités cumulées `156–171` sur `80 000` pas).
- **`E7` (Combinaison `E3c + E5d`)** : aucune synergie ; contraste d'interaction `E7 - E3c - E5d + E1 = -1,5967 pt` en moyenne, avec trois politiques dégénérées constantes (`Cash`, `Short`, `Long 200 %`).

---

## 3. Robustesse chronologique multi-fenêtres (`Phase 5B` — `V1–V4`, 108 évaluations)

Extension de cinq configurations (`B0`, `E1`, `E3c`, `E5d`, `E7`) aux quatre fenêtres `V1–V4` (`45` entraînements nouveaux + `15` historiques `V4` = `60` évaluations apprenantes et `48` références dédupliquées). Source : [`results/R_ranking.csv`](../results/R_ranking.csv), [`results/R_by_window.csv`](../results/R_by_window.csv).

| Stratégie | V1 (%) | V2 (%) | V3 (%) | V4 (%) | Moyenne (%) | Écart-type (pts, $n=12$) | Pire essai (%) | Excès moy. (pts) | Positifs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **E5d** *(retenue)* | `+0,46` | `-4,00` | `+2,61` | `+2,06` | **`+0,2842`** | **`9,7478`** | **`-23,00`** | **`+4,2492`** | **`7/12`** |
| **E1** | `+1,15` | `-6,73` | `-6,84` | `+1,93` | `-2,6225` | `12,6204` | `-32,73` | `+1,3425` | `5/12` |
| **E3c** | `+4,97` | `-16,23` | `-0,53` | `+0,94` | `-2,7125` | `11,1488` | `-32,95` | `+1,2525` | `6/12` |
| **E7** | `+4,97` | `-22,08` | `-0,95` | `-0,53` | `-4,6458` | `13,2704` | `-32,94` | `-0,6808` | `4/12` |
| **B0** | `-8,22` | `-24,64` | `-10,56` | `-1,65` | `-11,2675` | `12,7268` | `-34,82` | `-7,3025` | `2/12` |
| *Short (-100 %)* | `-4,28` | `+15,73` | `+2,84` | `+1,53` | `+3,9550` | `7,6323` | `-4,28` | `+7,9200` | `9/12` |
| *Cash (0 %)* | `0,00` | `0,00` | `0,00` | `0,00` | `0,0000` | `0,0000` | `0,00` | `+3,9650` | `0/12` |
| *Marché* | `+4,27` | `-15,74` | `-2,85` | `-1,54` | `-3,9650` | — | `-15,74` | `0,0000` | `3/12` |
| *Buy & Hold* | `+4,26` | `-15,75` | `-2,86` | `-1,55` | `-3,9750` | `7,6323` | `-15,75` | `-0,0100` | `3/12` |
| *Random* | `+4,35` | `-12,26` | `-9,92` | `-13,41` | `-7,8117` | `9,5735` | `-18,59` | `-3,8467` | `2/12` |

**Décision pré-test** : `E5d` domine les autres candidats apprenants sur tous les critères agrégés (`+11,55 pts` vs `B0`, réduction des changements d'action de `62,3 %` : `239,17 -> 90,08`, plus faible dispersion inter-fenêtres `3,00 pts`) et est figée comme modèle officiel (graine historique `42`) avant toute mesure sur `evaluation.pkl`. En revanche, `Short` la dépasse de `3,67 pts` sur ces fenêtres globalement baissières : aucune supériorité générale du RL n'est établie.

---

## 4. `E8` — Prioritized Experience Replay (PER, 48 entraînements, 43 860 transitions)

Extension exploratoire post-test comparant le rejeu proportionnel PER (`src/agents/per.py`, priorité brute $\lvert\text{TD}\rvert + 10^{-6}$, $\beta : 0,4 \to 1,0$ linéaire sur `19 751` mises à jour, normalisation IS globale) au contrôle uniforme sans remise `E5d`. `E8u` ($\alpha = 0$) sert de contrôle **uniforme avec remise**. Sources : [`results/per_robustness/`](../results/per_robustness/), [`results/per_diagnostics/`](../results/per_diagnostics/), [`figures/per_diagnostics/`](../figures/per_diagnostics/).

### Résultats financiers globaux et décomposition comptable (`V1–V4`, $n = 12$)

| Agent | $\alpha$ | Rendement exact (%) | V1 / V2 / V3 / V4 (%) | MaxDD (%) | Vol. h (%) | Sharpe h | Sortino h | Holding P&L (USDT) | Comm. (USDT) | Intérêts nets | P&L net (USDT) | Turnover |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **E5d** | — | **`+0,2849`** | `+0,46 / -4,00 / +2,61 / +2,07` | **`10,94`** | **`0,3721`** | **`0,002348`** | **`0,004452`** | `+15,72` | `12,84` | `-0,0375` | **`+2,85`** | `141,76` |
| **E8u** | `0,0` | `-4,8601` | `-1,00 / -8,95 / -1,54 / -7,96` | `15,09` | `0,4410` | `-0,014368` | `-0,018538` | `-24,08` | `24,51` | `-0,0151` | `-48,60` | `256,04` |
| **E8a** | `0,3` | `-5,5845` | `-2,03 / -14,56 / -5,10 / -0,65` | `14,33` | `0,4399` | `-0,012793` | `-0,016262` | `-2,69` | `53,16` | `-0,0021` | `-55,84` | `559,37` |
| **E8b** | `0,6` | `-7,0127` | `-0,70 / -17,33 / -7,28 / -2,74` | `13,35` | `0,3737` | `-0,022952` | `-0,028161` | `-40,58` | `29,49` | `-0,0564` | `-70,13` | `305,93` |
| **E8c** | `1,0` | `-6,1219` | `-3,15 / -13,11 / -6,05 / -2,17` | `14,84` | `0,4682` | `-0,015282` | `-0,021178` | `-51,82` | **`9,38`** | `-0,0107` | `-61,22` | **`100,28`** |

### Distribution exacte des actions (`8 772` décisions par configuration)

| Agent | Short `-1` (%) | Cash `0` (%) | Long `+0,5` (%) | Long `+1` (%) | Long `+2` (%) |
|---|---:|---:|---:|---:|---:|
| **E5d** | `49,13` | `7,46` | `21,63` | `9,96` | `11,82` |
| **E8u** | `22,44` | `7,64` | `7,91` | `40,65` | `21,36` |
| **E8a** | `17,61` | `16,35` | `23,50` | `10,98` | `31,57` |
| **E8b** | `26,32` | `22,96` | `18,33` | `19,48` | **`12,90`** |
| **E8c** | `24,69` | `11,83` | `21,20` | `12,73` | `29,54` |

*(Vérifié sur `results/per_diagnostics/run_summary.csv` : `E8b Long +2 = 12,9047 %`, corrigé en `12,90 %`.)*

**Conclusion `E8`** : aucune variante PER ne bat `E5d` sur aucune fenêtre interne (ni sur `V4` : `E8a -0,65 %`, `E8c -2,17 %`, `E8b -2,74 %`, `E8u -7,96 %`). `E8a` génère `4,14×` les commissions de `E5d` (`53,16 USDT`), tandis que `E8c` réduit les commissions de `26,9 %` mais subit de lourdes pertes directionnelles (`-51,82 USDT`). Toutes les variantes PER prennent une exposition cible moyenne positive sur des fenêtres globalement baissières. Le PER implémenté en `E8` n'est pas retenu comme référence (ses pistes de correction — échantillonnage stratifié et normalisation IS par batch — sont détaillées dans [`docs/exploratory-roadmap.md`](exploratory-roadmap.md)).

---

## 5. `E9` — Facteur d'actualisation $\gamma$ (48 entraînements, 43 860 transitions)

Variation isolée de `--gamma` (`0,90`, `0,95`, `0,98`, `0,995`) par rapport au contrôle historique `E5d` ($\gamma = 0,99$, replay uniforme sans remise). Les 4 *smoke tests* `E9` ont été validés localement avant exécution complète sans être commités dans `results/E9*_smoke_*`. Sources : [`results/gamma_v4/`](../results/gamma_v4/), [`results/gamma_robustness/`](../results/gamma_robustness/), [`results/gamma_diagnostics/`](../results/gamma_diagnostics/), [`figures/gamma_diagnostics/`](../figures/gamma_diagnostics/).

### Résultats V4 et robustesse financière `V1–V4` ($n = 12$ validations)

| Agent | $\gamma$ | Moy. V4 (%) | Rendement exact V1–V4 (%) | V1 / V2 / V3 / V4 exact (%) | MaxDD (%) | Vol. h (%) | Sharpe h | Sortino h | Holding P&L (USDT) | Comm. (USDT) | P&L net (USDT) | Turnover |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **E5d** | `0,990` | **`+2,06`** | `+0,2849` | `+0,46 / -4,00 / +2,61 / +2,07` | `10,94` | **`0,3721`** | **`0,002348`** | **`0,004452`** | `+15,72` | `12,84` | `+2,85` | `141,76` |
| **E9a** | `0,900` | `-5,69` | `-3,4136` | `+1,75 / -6,07 / -3,63 / -5,69` | `12,93` | `0,4663` | `-0,005097` | `-0,005199` | `-4,76` | `29,37` | `-34,14` | `334,82` |
| **E9b** | `0,950` | `+0,51` | `-2,4186` | `-0,87 / -4,74 / -4,58 / +0,51` | `10,75` | `0,4033` | `-0,010431` | `-0,014449` | `-13,70` | **`10,46`** | `-24,19` | **`105,85`** |
| **E9c** | `0,980` | `-7,25` | `-4,3377` | `+4,24 / -16,03 / +1,69 / -7,26` | `12,51` | `0,3966` | `-0,010811` | `-0,012412` | `-25,47` | `17,89` | `-43,38` | `184,33` |
| **E9d** | `0,995` | `-0,40` | **`+1,5815`** | `+5,79 / +0,23 / +0,71 / -0,40` | **`9,34`** | `0,3804` | `-0,000970`¹ | `0,000504`¹ | **`+36,55`** | `20,68` | **`+15,81`** | `199,53` |

> ¹ **Divulgation `NaN` (`E9d`)** : le run `R_V3_E9d_seed44` demeure `100 %` en Cash (rendement `0,0 %`, volatilité horaire `0,0 %`), produisant `NaN` pour Sharpe et Sortino. Les moyennes Sharpe et Sortino de `E9d` sont donc calculées sur **`n = 11/12`** runs valides (contre `12/12` pour `E5d`, `E9a`, `E9b` et `E9c`). Intérêts nets moyens : `-0,0104` à `-0,0617 USDT`.

**Distribution des actions `E9d` vs `E5d`** : `E9d` répartit ses décisions sur `37,57 %` Short, `8,96 %` Cash, `18,49 %` Long `0,5`, `15,01 %` Long `1`, `19,96 %` Long `2` (exposition cible signée `+27,33 %`, changements `17,15 %` des heures).

**Conclusion `E9`** : `E9d` ($\gamma = 0,995$) est le meilleur candidat exploratoire en rendement net moyen (`+1,5815 %`, soit `+1,30 pt` vs `E5d`), réduit le drawdown moyen (`9,34 %` vs `10,94 %`) et bat le marché dans `10/12` validations (`6/12` face à `E5d`). Toutefois, elle accroît les commissions de `61,1 %` (`20,68` vs `12,84 USDT`) et reste inférieure à `E5d` en Sharpe/Sortino moyens.

---

## 6. `E10` — Espaces d'actions (48 entraînements, 43 860 transitions)

Étude isolée de la granularité et du levier à partir du contrôle `E5d` ($\gamma = 0,99$). Les 4 *smoke tests* `E10` ont été validés localement sans être commités dans `results/E10*_smoke_*`. Sources : [`results/action_space_v4/`](../results/action_space_v4/), [`results/action_space_robustness/`](../results/action_space_robustness/), [`results/action_space_diagnostics/`](../results/action_space_diagnostics/), [`figures/action_space_diagnostics/`](../figures/action_space_diagnostics/).

### Espaces testés et bilan financier `V1–V4` ($n = 12$ validations)

| Agent | Positions | Actions / Param. | Rendement exact (%) | V1 / V2 / V3 / V4 exact (%) | Écart-type (pts) | MaxDD (%) | Vol. h (%) | Sharpe h | Sortino h | Holding P&L (USDT) | Comm. (USDT) | P&L net (USDT) | Turnover |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **E5d** | `[-1, 0, 0.5, 1, 2]` | `5` / `18 181` | `+0,2849` | `+0,46 / -4,00 / +2,61 / +2,07` | `9,75` | `10,94` | `0,3721` | `0,002348` | `0,004452` | `+15,72` | `12,84` | `+2,85` | `141,76` |
| **E10a** | `[-1, 0, 1]` | `3` / `17 923` | `-4,5866` | `-4,51 / -10,50 / +1,94 / -5,27` | `7,24` | `11,93` | `0,3284` | `-0,020579`¹ | `-0,026951`¹ | `-25,09` | `20,62` | `-45,87` | `214,82` |
| **E10b** | `[0, 0.5, 1]` | `3` / `17 923` | `-2,7722` | `+0,54 / -4,11 / -4,73 / -2,79` | `4,10` | `7,47` | `0,2581` | `-0,010494` | `-0,013689` | `-16,11` | `11,61` | `-27,72` | `118,58` |
| **E10c** | `[-1, -0.5, 0, 0.5, 1]` | `5` / `18 181` | `-2,0996` | `-0,21 / -6,79 / +0,61 / -2,01` | `5,65` | `7,71` | **`0,2369`** | `-0,012441` | `-0,016020` | `-10,29` | `10,70` | `-21,00` | `109,13` |
| **E10d** | `[-1, -0.5, 0, 0.25, 0.5, 0.75, 1]` | `7` / `18 439` | **`+1,3103`** | **`+2,07 / +2,08 / +0,71 / +0,39`** | **`3,71`** | **`6,31`** | `0,2400` | **`0,005783`** | **`0,009504`** | **`+19,55`** | **`6,45`** | **`+13,10`** | **`62,93`** |

> ¹ **Divulgation `NaN` (`E10a`)** : le run `R_V2_E10a_seed42` demeure `100 %` en Cash (`hourly_volatility = 0`), donnant **`n = 11/12`** runs valides pour Sharpe/Sortino sur `E10a` (contre `12/12` pour `E5d`, `E10b`, `E10c` et `E10d`). Intérêts nets moyens : `-0,1525 USDT` (`E10a`), `0,0000` (`E10b`, sans short ni levier), `-0,0069` (`E10c`), `-0,0014` (`E10d`).

**Conclusion `E10`** : **`E10d` offre le meilleur compromis empirique rendement / risque / coûts de toute l'étude**. Supprimer le levier `2×` et introduire une granularité fine (`0,25`, `0,50`, `0,75` représentent `59,48 %` de ses `8 772` décisions) améliore le rendement net exact de **`+1,03 pt`** (`+1,3103 %` vs `+0,2849 %`), **réduit les commissions de `49,8 %`** (`6,45` vs `12,84 USDT`), **réduit le drawdown moyen de `42,3 %`** (`6,31 %` vs `10,94 %`) et abaisse le turnover de `55,6 %` (`62,93×` vs `141,76×`), tout en restant positive en moyenne sur chacune des 4 fenêtres (`8/12` runs positifs, `9/12` au-dessus du marché). Des ajustements graduels plus fréquents (`15,06 %` vs `12,16 %`) coûtent donc nettement moins cher que des bascules brutales `-1 <-> +2`.

---

## 7. `E11` — Hyperparamètres d'entraînement (132 entraînements, 105 264 transitions)

Variation d'un seul hyperparamètre d'optimisation à la fois autour d'`E5d` (`buffer = 50 000`, `batch = 64`, `target_update = 250`, `train_freq = 4`). Les 11 *smoke tests* `E11` ont été validés localement sans être commités dans `results/E11*_smoke_*`. Sources : [`results/training_hyperparameters_v4/`](../results/training_hyperparameters_v4/), [`results/training_hyperparameters_robustness/`](../results/training_hyperparameters_robustness/), [`results/training_hyperparameters_diagnostics/`](../results/training_hyperparameters_diagnostics/), [`figures/training_hyperparameters_diagnostics/`](../figures/training_hyperparameters_diagnostics/).

### Bilan financier exact et budget d'optimisation (`V1–V4`, $n = 12$ validations)

| Agent | Paramètre modifié | Mises à jour / Transitions échant. | Moy. V4 (%) | Rendement exact V1–V4 (%) | MaxDD (%) | Vol. h (%) | Comm. (USDT) | Turnover | Sharpe h | Sortino h | Runs Sharpe valides |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **E5d** | Contrôle (`50k / 64 / 250 / 4`) | `19 751` / `1,26 M` | **`+2,06`** | **`+0,2849`** | `10,94` | `0,3721` | `12,84` | `141,76` | **`0,002348`** | `0,004452` | `12/12` |
| **E11i** | `target_update = 1 000` | `19 751` / `1,26 M` | `-6,13` | `-0,1319` | `10,40` | **`0,3559`** | **`4,40`** | **`43,75`** | `-0,001840` | `-0,000389` | `12/12` |
| **E11h** | `target_update = 500` | `19 751` / `1,26 M` | `-3,10` | `-0,7919` | **`9,73`** | `0,3683` | `18,23` | `191,93` | `0,001134` | **`0,012429`** | **`11/12`**¹ |
| **E11d** | `batch_size = 32` | `19 751` / `0,63 M` | `-1,83` | `-2,7676` | `11,96` | `0,4379` | `48,47` | `502,26` | `-0,006615` | `-0,007779` | `12/12` |
| **E11f** | `batch_size = 256` | `19 751` / `5,06 M` | `-3,91` | `-2,9907` | `13,61` | `0,4773` | `8,13` | `84,19` | `-0,006495` | `-0,006954` | `12/12` |
| **E11b** | `buffer_size = 25 000` | `19 751` / `1,26 M` | `-8,06` | `-3,5847` | `12,61` | `0,3983` | `26,00` | `272,57` | `-0,011616` | `-0,015612` | `12/12` |
| **E11c** | `buffer_size = 100 000`² | `19 751` / `1,26 M` | `-1,19` | `-4,2263` | `12,35` | `0,3738` | `12,43` | `122,87` | `-0,013673` | `-0,015432` | `12/12` |
| **E11k** | `train_freq = 8` | `9 876` / `0,63 M` | `-3,26` | `-5,4616` | `13,49` | `0,4397` | `13,91` | `146,79` | `-0,014147` | `-0,018112` | **`11/12`**¹ |
| **E11e** | `batch_size = 128` | `19 751` / `2,53 M` | `-2,36` | `-5,8858` | `14,96` | `0,5050` | `16,46` | `167,79` | `-0,014622` | `-0,019835` | `12/12` |
| **E11j** | `train_freq = 1` | `79 001` / `5,06 M` | `-0,24` | `-6,3713` | `14,82` | `0,4397` | `33,94` | `361,90` | `-0,011495` | `-0,011880` | `12/12` |
| **E11a** | `buffer_size = 10 000` | `19 751` / `1,26 M` | `-9,54` | `-7,4512` | `14,39` | `0,4495` | `32,20` | `354,66` | `-0,019380` | `-0,026223` | `12/12` |
| **E11g** | `target_update = 100` | `19 751` / `1,26 M` | `-10,19` | `-8,7605` | `16,73` | `0,4170` | `52,82` | `572,18` | `-0,026261` | `-0,035279` | **`11/12`**¹ |

> ¹ **Divulgation `NaN` (`E11g`, `E11h`, `E11k`)** : trois runs demeurent `100 %` en Cash (`E11g_hyperparameters_seed42`, `R_V2_E11h_seed44`, `E11k_hyperparameters_seed42`) ; leurs ratios Sharpe et Sortino sont `NaN` et les moyennes correspondantes portent sur **`n = 11/12`** runs valides.
> ² Le tampon `100 000` (`E11c`) n'atteint au maximum que `80 000` transitions remplies sur un budget de `80 000` pas.

### Enseignements clés de `E11`

- **`E5d` conserve le meilleur rendement moyen de `E11`** : les hyperparamètres historiques (`50k / 64 / 250 / 4`) restent les plus équilibrés pour le rendement.
- **Ralentir la synchronisation cible réduit drastiquement le churn** : **`E11i` (`target_update = 1 000`) réduit les commissions de `65,8 %`** (`4,40` vs `12,84 USDT`) et le turnover de `69,1 %` (`43,75×` vs `141,76×`), tout en restant proche de l'équilibre (`-0,1319 %`, `6/12` positifs). À l'inverse, une cible trop nerveuse (`E11g`, `100`) provoque le pire rendement (`-8,76 %`), le pire drawdown (`16,73 %`) et les frais les plus élevés (`52,82 USDT`).
- **Holding P&L masqué par les frais (`E11d`)** : `batch_size = 32` génère un Holding P&L positif (`+20,80 USDT`) mais paye `48,47 USDT` de commissions, aboutissant à `-2,77 %` net.
- **Décorrélation loss TD / qualité financière (`E11j`)** : quadrupler la fréquence d'updates (`79 001` mises à jour) produit la plus faible MSE finale moyenne (`0,000031`), mais un rendement net de `-6,37 %` et `33,94 USDT` de frais.

---

## 8. Synthèse transversale et limites statistiques

### Comparatif des meilleurs candidats exploratoires (`V1–V4`)

| Candidat | Famille | Rendement exact (%) | MaxDD (%) | Commissions (USDT) | Turnover | Points forts / réserves |
|---|---|---:|---:|---:|---:|---|
| **`E5d`** *(officiel gelé)* | Exploration ($\varepsilon_{\min}=0,10$) | `+0,2849` | `10,94` | `12,84` | `141,76` | Référence officielle ; bon Sharpe moyen (`0,00235`) |
| **`E9d`** *(prioritaire)* | Discount ($\gamma=0,995$) | **`+1,5815`** | `9,34` | `20,68` | `199,53` | Meilleur rendement moyen (`10/12` > marché), mais frais `+61 %` et `n=11/12` Sharpe |
| **`E10d`** *(prioritaire)* | Actions (`7` pos. sans levier) | `+1,3103` | **`6,31`** | `6,45` | `62,93` | Meilleur compromis global : MDD `-42,3 %`, frais `-49,8 %`, `4/4` fenêtres positives |
| **`E11i`** *(secondaire)* | Cible (`target_update=1000`) | `-0,1319` | `10,40` | **`4,40`** | **`43,75`** | Frais `-65,8 %`, turnover `-69,1 %` ; candidat naturel pour combinaison `E14` |

### Limites statistiques et méthodologiques

1. **Biais de sélection sur fenêtres réutilisées** : `V1–V3` faisaient partie de l'historique d'entraînement initial de `V4` et les 42 configurations ont été comparées rétrospectivement sur les mêmes 4 fenêtres `V1–V4`. Sans correction pour tests multiples (*Holm-Bonferroni*, *Deflated Sharpe Ratio*), les écarts observés sont purement descriptifs.
2. **Faible puissance statistique ($n = 3$ graines)** : sur une fenêtre donnée, les trois graines rejouent exactement la même série de prix ; `12` validations ne constituent pas `12` régimes de marché indépendants.
3. **Cas dégénérés `100 %` Cash (`NaN`)** : cinq runs (`R_V3_E9d_seed44`, `R_V2_E10a_seed42`, `E11g_hyperparameters_seed42`, `R_V2_E11h_seed44`, `E11k_hyperparameters_seed42`) adoptent une politique constante Cash ; le socle DRY exporte désormais explicitement `n_valid_sharpe` et `n_valid_sortino` pour éviter tout biais silencieux.
4. **Nature comptable (non contrefactuelle) de la décomposition P&L** : le *Holding P&L* est mesuré le long de la trajectoire effectivement soumise aux commissions et ne représente pas le rendement qu'aurait atteint un agent réentraîné sans frais.
5. **Budget d'interactions vs budget de calcul** : en `E11`, modifier `train_freq` ou `batch_size` modifie simultanément le nombre de mises à jour (`9 876` à `79 001`) et le nombre de synchronisations cible (`19` à `316`).
