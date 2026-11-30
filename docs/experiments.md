# Synthèse scientifique des expériences (`B0`, `E1–E13`)

Synthese des 59 configurations experimentales, 583 entrainements complets, 50 millions d'interactions et 159 graphiques. Les sections datees conservent les cumuls historiques.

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

1. **Biais de sélection sur fenêtres réutilisées** : `V1–V3` faisaient partie de l'historique d'entraînement initial de `V4` et les 51 configurations ont été comparées rétrospectivement sur les mêmes 4 fenêtres `V1–V4`. Sans correction pour tests multiples (*Holm-Bonferroni*, *Deflated Sharpe Ratio*), les écarts observés sont purement descriptifs.
2. **Faible puissance statistique ($n = 3$ graines)** : sur une fenêtre donnée, les trois graines rejouent exactement la même série de prix ; `12` validations ne constituent pas `12` régimes de marché indépendants.
3. **Cas dégénérés `100 %` Cash (`NaN`)** : cinq runs (`R_V3_E9d_seed44`, `R_V2_E10a_seed42`, `E11g_hyperparameters_seed42`, `R_V2_E11h_seed44`, `E11k_hyperparameters_seed42`) adoptent une politique constante Cash ; le socle DRY exporte désormais explicitement `n_valid_sharpe` et `n_valid_sortino` pour éviter tout biais silencieux.
4. **Nature comptable (non contrefactuelle) de la décomposition P&L** : le *Holding P&L* est mesuré le long de la trajectoire effectivement soumise aux commissions et ne représente pas le rendement qu'aurait atteint un agent réentraîné sans frais.
5. **Budget d'interactions vs budget de calcul** : en `E11`, modifier `train_freq` ou `batch_size` modifie simultanément le nombre de mises à jour (`9 876` à `79 001`) et le nombre de synchronisations cible (`19` à `316`).


---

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

- [Robustesse](../results/feature_engineering_robustness/)
- [Graphiques de robustesse](../figures/feature_engineering_robustness/)
- [Diagnostics financiers](../results/feature_engineering_diagnostics/)
- [Graphiques financiers](../figures/feature_engineering_diagnostics/)

### Etat consolide du projet

- 51 configurations experimentales.
- 487 entrainements complets : 486 experimentaux et 1 final.
- 38 960 000 interactions hors smoke tests.
- 225 tests reussis.
- 134 graphiques generes.
- E12 terminee experimentalement.
- Prochain jalon : finalisation de l'integration, puis E13.

### E13 - Prochaines investigations

Etudier les budgets d'apprentissage, les conditions
initiales, les periodes d'entrainement, les checkpoints
et la distinction terminaison/troncature.

Auditer d'abord les donnees disponibles et le code.
Conserver le protocole chronologique, le controle E5d
et la protection du modele officiel.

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
