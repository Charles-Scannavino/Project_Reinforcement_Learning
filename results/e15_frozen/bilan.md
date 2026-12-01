# E15 · Décisions à poids gelés

Campagne du 1er décembre 2026. La comparaison primaire et les critères de sélection ont été publiés en v2.21 au commit `9013764` avant la campagne. Les 144 trajectoires utilisent les mêmes poids, bougies internes, graines et portefeuilles initiaux que les 48 témoins E14 archivés. Chaque portefeuille démarre en cash avec 1 000 USDT. Les quatre séries de mesures témoins correspondent exactement au diagnostic E14. Les 105 264 transitions se terminent sans faillite. Le temps cumulé de chargement et de simulation des épisodes est de 18,52 secondes sur CPU.

## Comparaison primaire

E5d avec seuil et confirmation atteint +1,893 % de rendement moyen, contre +0,285 % pour E5d glouton. Le gain apparié moyen est de +1,608 point, le gain médian de +0,614 point, avec 8 victoires sur 12 paires. Le rendement médian de la politique est de +3,083 % et son écart-type de 8,673 points. Les critères exploratoires préétablis sont atteints.

| Mesure moyenne | E5d glouton | E5d filtré | Écart |
|---|---:|---:|---:|
| Rendement net (%) | +0,285 | +1,893 | +1,608 pp |
| Drawdown maximal (%) | 10,938 | 9,127 | −1,812 pp |
| Commissions (USDT) | 12,836 | 4,282 | −8,554 |
| Turnover cumulé | 141,761 | 45,193 | −96,568 |
| Valeur absolue moyenne de la position cible | 0,934 | 0,984 | +0,050 |

Les commissions diminuent de 66,6 % et le turnover de 68,1 %. Sur le gain net moyen de 16,08 USDT par portefeuille, 8,55 USDT correspondent à des commissions évitées. Le solde de 7,53 USDT combine les différences de résultat directionnel et d’intérêts. Le filtre maintient plus longtemps certaines expositions.

| Bloc | Rendement filtré (%) | Gain net (pp) | Écart de frais (USDT) | Écart de turnover | Écart de drawdown (pp) | Paires gagnées |
|---|---:|---:|---:|---:|---:|---:|
| V1 | +5,338 | +4,876 | −0,140 | −1,338 | −0,489 | 3/3 |
| V2 | −3,809 | +0,186 | −24,394 | −288,945 | −2,568 | 1/3 |
| V3 | +1,663 | −0,943 | −2,784 | −26,995 | −2,709 | 2/3 |
| V4 | +4,380 | +2,313 | −6,896 | −68,993 | −1,481 | 2/3 |
| Graine 42 | +0,940 | +0,350 | −1,940 | −19,276 | +0,011 | 3/4 |
| Graine 43 | +5,499 | −0,798 | −7,348 | −69,830 | −0,894 | 2/4 |
| Graine 44 | −0,760 | +5,272 | −16,373 | −200,597 | −4,552 | 3/4 |

La réduction des commissions et du turnover est observée dans chaque fenêtre et pour chaque graine en moyenne. Le gain net est moins stable. En V1 avec la graine 44, il atteint +13,49 points. En V3 avec la graine 43, il descend à −8,05 points. Sur les seules graines 42 et 43, la moyenne des huit gains est de −0,224 point. Les sept nouvelles graines appariées prévues pour E14bis permettront d’examiner cette sensibilité sur les quatre mêmes périodes.

## Comparaisons des douze politiques

Chaque résultat est calculé par rapport au témoin glouton du même modèle. L’admissibilité exige un gain moyen positif, des gains moyens dans au moins trois fenêtres, une baisse stricte des frais et du turnover et un drawdown moyen au plus égal au témoin. Les écarts absolus inférieurs ou égaux à 10⁻⁹ sont traités comme des égalités numériques.

| Modèle | Filtre | Rendement (%) | Gain (pp) | Frais (USDT) | Drawdown (%) | Fenêtres en gain | Admissible |
|---|---|---:|---:|---:|---:|---:|---|
| E5d | Seuil | +0,800 | +0,515 | 10,917 | 9,052 | 3/4 | Oui |
| E5d | Confirmation | +4,858 | +4,573 | 5,690 | 9,097 | 3/4 | Oui |
| E5d | Combiné, primaire | +1,893 | +1,608 | 4,282 | 9,127 | 3/4 | Oui |
| E10d | Seuil | +0,485 | −0,825 | 4,131 | 5,997 | 1/4 | Non |
| E10d | Confirmation | +0,832 | −0,478 | 2,080 | 5,844 | 1/4 | Non |
| E10d | Combiné | +1,111 | −0,199 | 1,352 | 5,638 | 1/4 | Non |
| 10111 | Seuil | +1,613 | −0,191 | 3,055 | 9,414 | 2/4 | Non |
| 10111 | Confirmation | +2,444 | +0,639 | 3,805 | 8,575 | 3/4 | Oui |
| 10111 | Combiné | +2,242 | +0,438 | 0,730 | 8,205 | 3/4 | Oui |
| 11010 | Seuil | +2,927 | +1,103 | 1,840 | 4,550 | 3/4 | Oui |
| 11010 | Confirmation | +2,858 | +1,034 | 1,323 | 4,528 | 1/4 | Non |
| 11010 | Combiné | +2,446 | +0,622 | 0,476 | 4,054 | 1/4 | Non |

Six politiques sur douze sont admissibles. Selon le départage prévu par le gain de la pire fenêtre, `11010` avec seuil arrive premier (−0,384 point), devant E5d combiné (−0,943). Son gain médian apparié est toutefois de −0,070 point, avec seulement 4 victoires sur 12. E5d avec confirmation seule donne le meilleur rendement moyen. E10d perd du rendement avec chacun des trois filtres malgré des frais réduits. Ces résultats orientent la confirmation des politiques complètes après E16. La sélection porte exclusivement sur V1–V4, quatre fenêtres réutilisées.

**Reproductibilité.** Le seuil compare l’écart entre l’action préférée et la position courante à 10 % de l’amplitude des Q du modèle dans l’état courant. La confirmation exige deux signaux successifs pour la même action. Dans le filtre combiné, un signal sous le seuil interrompt la confirmation. Le fichier du protocole consigne les empreintes des scripts et des entrées. [Protocole](protocol.json) · [Paires](analysis/paired.csv) · [Classement selon les critères](analysis/summary.csv) · [Détail par fenêtre](diagnostics/by_window.csv) · [Détail par graine](diagnostics/by_seed.csv) · [Figure primaire](diagnostics/comparaison_primaire.png).
