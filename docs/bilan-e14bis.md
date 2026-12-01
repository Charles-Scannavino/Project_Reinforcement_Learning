# E14bis · Confirmation du filtre combiné sur sept nouvelles graines

**Le gain d’E5d combiné face à son glouton est confirmé sur V1–V4.** Il atteint +3,400 points de rendement net, IC à 95 % [+1,737 ; +5,120]. Le filtre réduit une perte moyenne de −5,286 % à −1,886 %. Les sept initialisations sont nouvelles. Le marché et les quatre fenêtres internes avaient déjà servi à choisir les candidats.

## Résultats financiers

Moyennes par épisode sur les 28 blocs fenêtre–graine, avec 1 000 USDT au départ en cash. Médiane et écart-type décrivent les 28 rendements. Le drawdown est la perte maximale depuis un sommet sur chaque trajectoire. Le turnover additionne le notionnel échangé rapporté à la valeur courante du portefeuille. L’effet signé des intérêts reproduit le mécanisme de dette de `gym-trading-env==0.3.5`.

| Politique | Rendement net (%) | Médiane (%) | Écart-type (pt) | Drawdown (%) | Commissions (USDT) | Effet intérêts (USDT) | Turnover |
|---|---:|---:|---:|---:|---:|---:|---:|
| E5d glouton | −5,286 | −4,873 | 10,256 | 13,933 | 32,307 | −0,057 | 344,597 |
| E5d combiné | −1,886 | −0,513 | 8,339 | 11,486 | 8,258 | −0,015 | 83,669 |
| E5d confirmation seule | −4,808 | −3,305 | 10,245 | 13,485 | 13,400 | −0,023 | 143,904 |
| E10d glouton | −1,365 | −1,068 | 5,564 | 6,781 | 8,312 | −0,023 | 84,112 |
| 11010 glouton | −0,372 | −1,164 | 7,087 | 8,215 | 20,310 | −0,011 | 206,148 |
| 11010 seuil | +1,287 | +0,376 | 5,792 | 6,393 | 12,534 | −0,007 | 126,650 |

Sur les 34,003 USDT gagnés en moyenne par le combiné face à son glouton, 24,048 proviennent des commissions évitées, 9,913 de la variation du P&L de détention et 0,042 de l’effet des intérêts. Le combiné réduit les frais de 74,4 % et le turnover de 75,7 %. En absolu, la stratégie 11010 avec seuil présente ici le seul rendement moyen positif et le drawdown moyen le plus faible. E10d conserve le plus faible écart-type. [Attribution des 168 trajectoires](../results/confirmation_post_e16/diagnostics/attribution.csv) · [Expositions et synthèse](../results/confirmation_post_e16/diagnostics/politiques.csv).

## Comparaisons appariées préétablies

Chaque contraste soustrait la référence dans le même couple fenêtre–graine. L’IC percentile à 95 % repose sur 10 000 rééchantillonnages des sept graines entières, chacune conservant ses quatre fenêtres, avec la graine NumPy 20261201. Seule la première ligne porte la décision confirmatoire. Les autres intervalles sont descriptifs.

| Candidat moins référence | Gain net (pt) | IC à 95 % (pt) | Δ drawdown (pt) | Δ frais (USDT) | Δ turnover |
|---|---:|---:|---:|---:|---:|
| E5d combiné − E5d glouton | +3,400 | [+1,737 ; +5,120] | −2,446 | −24,048 | −260,929 |
| E5d confirmation − E5d glouton | +0,478 | [−1,827 ; +3,404] | −0,448 | −18,907 | −200,693 |
| 11010 seuil − 11010 glouton | +1,660 | [+0,870 ; +2,424] | −1,822 | −7,776 | −79,498 |
| 11010 seuil − E10d glouton | +2,652 | [−1,592 ; +6,207] | −0,388 | +4,222 | +42,538 |
| 11010 seuil − E5d combiné | +3,173 | [−1,706 ; +7,544] | −5,093 | +4,276 | +42,981 |
| E5d combiné − E10d glouton | −0,521 | [−3,373 ; +2,282] | +4,705 | −0,053 | −0,443 |

Le seuil sur 11010 améliore son propre glouton. Les écarts de rendement entre cette politique complète et les deux autres références restent incertains. [Figure des six contrastes](../results/confirmation_post_e16/diagnostics/contrastes.png) · [168 différences appariées](../results/confirmation_post_e16/execution/paires.csv).

## Stabilité du résultat primaire

| Graine | 45 | 46 | 47 | 48 | 49 | 50 | 51 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Gain sur les quatre fenêtres (pt) | −0,549 | +4,413 | +7,718 | +2,799 | +2,829 | +3,972 | +2,619 |
| Gain après retrait de cette graine (pt) | +4,059 | +3,232 | +2,681 | +3,501 | +3,495 | +3,305 | +3,530 |

Trois fenêtres sur quatre sont en gain, V1 (+2,364 points), V2 (+2,255) et surtout V4 (+9,916). V3 perd 0,935 point. Six graines sur sept sont en gain. La médiane des 28 écarts est de +1,648 point, leur écart-type de 7,343 et la pire paire perd 8,461 points (V3, graine 48). Même le retrait de la graine 47, la plus favorable, laisse +2,681 points. La borne inférieure du bootstrap est positive, tous les retraits sont positifs, les seuils de fenêtres et de graines sont atteints et les trois contraintes de risque et d’activité sont satisfaites. La graine 44 reste dans l’historique de sélection, hors de ces 28 paires. [Figure de stabilité](../results/confirmation_post_e16/diagnostics/stabilite.png) · [Sept retraits pour chacun des six contrastes](../results/confirmation_post_e16/execution/analyse.json).

| Rendement moyen (%) | V1 | V2 | V3 | V4 |
|---|---:|---:|---:|---:|
| E5d glouton | −1,088 | −9,630 | −1,565 | −8,861 |
| E5d combiné | +1,276 | −7,375 | −2,500 | +1,056 |
| E5d confirmation | −1,170 | −8,213 | −3,720 | −6,130 |
| E10d glouton | −0,130 | −0,863 | −2,691 | −1,776 |
| 11010 glouton | −1,521 | +2,216 | +1,109 | −3,293 |
| 11010 seuil | −0,627 | +4,708 | +1,205 | −0,137 |

En V2, le combiné améliore le glouton malgré une perte absolue de 7,375 % et un drawdown moyen de 22,740 %. Le résultat agrégé dépend donc aussi du régime de marché. [Diagnostics par fenêtre](../results/confirmation_post_e16/execution/par_window.csv) · [Diagnostics par graine](../results/confirmation_post_e16/execution/par_seed.csv).

## Mise en perspective E14, E15 et E16

Sur les graines 42–44, les moyennes E14 des gloutons E5d, E10d et 11010 étaient respectivement +0,285 %, +1,310 % et +1,824 %. Elles deviennent négatives sur 45–51. En E15, le combiné gagnait +1,608 point face à E5d et perdait 0,224 point après retrait de la graine 44. E14bis reproduit le gain relatif sur d’autres initialisations et observe sa persistance aux sept retraits. La confirmation seule, première en moyenne en E15 (+4,858 %), tombe à −4,808 %. Son gain apparié inclut zéro dans l’IC et devient négatif après retrait de la graine 46 (−0,723 point).

En E16, la moyenne des Q à sept actions (+1,015 %) perdait 0,296 point face à E10d tout en réduisant son drawdown de 1,620 point. Aucun ensemble ne remplissait ses critères. Les ensembles n’ont pas été évalués sur les graines 45–51. Une différence de moyennes entre campagnes mêlerait politique et initialisation. [Bilan des filtres et ensembles sur 42–44](bilan-e15-e16.md).

## Exécution et intégrité

Le 1er décembre 2026 à Paris, la campagne a commencé à 21 h 07 min 23 s. La fin des entraînements est signalée à 21 h 31 min 34 s après 24 min 11 s. Le fichier d’analyse et le journal complet des évaluations sont datés de 21 h 31 min 46 s. Les 84 poids ont des SHA-256 distincts. Les 84 historiques totalisent 6 720 000 interactions et 1 659 084 mises à jour. Les 168 épisodes ont été rejoués à poids gelés sur 122 808 transitions, sans faillite, avec un résidu comptable horaire maximal de 0 USDT. Les agrégats, le bootstrap et les analyses de retrait ont été reproduits. Les dix sources et deux plans du protocole, le moteur d’exécution, les 63 entrées du manifeste E14 et le gel officiel de six artefacts ont été contrôlés. Le processus s’est arrêté, stderr est vide et stdout atteint 168/168. [Audit](../results/confirmation_post_e16/diagnostics/audit.json) · [Protocole fixé avant la campagne](protocole-e14bis-apres-e16.md).

Pour reproduire uniquement la clôture à partir des poids locaux, utiliser `uv run python -m studies.close_post_e16 --output <nouveau-dossier>`. La commande reproduit les agrégats dans un répertoire temporaire, rejoue les six politiques et produit les deux figures. Le contrôle du gel lit les empreintes des artefacts officiels. Toutes les mesures financières de la campagne proviennent exclusivement de V1–V4.
