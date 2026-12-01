# E15 et E16 · Filtres de décision et ensembles à poids gelés

**Le filtre combiné sur E5d franchit les critères E15. Aucun ensemble ne franchit les critères E16.** Le filtrage apporte des économies de transactions sur les quatre fenêtres internes. Son gain net dépend toutefois de la graine d’apprentissage. L’ensemble à sept actions réduit le risque au prix d’une hausse des coûts face à E10d. Sur la base de ces observations, E14bis propose de confirmer les filtres et de conserver E10d comme référence de stabilité.

Les deux campagnes partent en cash avec 1 000 USDT, sur V1–V4 et les graines 42–44. Les témoins gloutons proviennent de l’audit E14. E15 compte 144 trajectoires et E16 en compte 48, toutes à poids gelés. E16 s’est achevée le 1er décembre 2026 à 20 h 02 min 40 s, heure de Paris. Les 35 088 transitions E16 ont été réconciliées sans faillite, pour 8,44 secondes cumulées de chargement et de simulation des épisodes. Les 72 témoins individuels utilisés dans les 144 comparaisons E16 concordent avec les quatre mesures financières archivées, à moins de 10⁻¹⁵ près après relecture CSV. Les 63 empreintes du manifeste E14 et les six artefacts du gel officiel ont été contrôlés.

## Rendement, risque et activité de transaction

Chaque ligne décrit douze couples fenêtre–graine. Les drawdowns et les frais sont des moyennes par trajectoire. Le turnover cumule, à chaque transaction, le notionnel échangé rapporté à la valeur du portefeuille. Une unité de turnover correspond donc à une fois la valeur courante du portefeuille échangée.

| Politique | Rendement net moyen (%) | Drawdown moyen (%) | Frais moyens (USDT) | Turnover moyen |
|---|---:|---:|---:|---:|
| E5d glouton, témoin à cinq actions | +0,285 | 10,938 | 12,836 | 141,761 |
| E5d combiné, primaire E15 | +1,893 | 9,127 | 4,282 | 45,193 |
| E5d confirmation seule, meilleure moyenne E15 | +4,858 | 9,097 | 5,690 | 57,357 |
| `11010` seuil seul, premier au départage E15 | +2,927 | 4,550 | 1,840 | 17,934 |
| E10d glouton, témoin à sept actions | +1,310 | 6,315 | 6,449 | 62,927 |
| E16 cinq actions, vote | +0,135 | 11,235 | 3,603 | 36,564 |
| E16 cinq actions, moyenne des Q | −1,751 | 11,252 | 21,927 | 234,636 |
| E16 sept actions, vote | +1,415 | 5,330 | 7,501 | 73,164 |
| E16 sept actions, moyenne des Q, primaire | +1,015 | 4,695 | 6,644 | 65,964 |

**E15.** E5d combiné gagne 1,608 point en moyenne face au glouton, avec des commissions réduites de 66,6 % et un turnover réduit de 68,1 %. Il gagne dans trois fenêtres et huit paires. Son gain tombe à −0,224 point quand on retire la graine 44. La confirmation seule présente une dépendance encore plus forte (+14,606 points pour la graine 44, −0,739 et −0,148 pour les deux autres). Pour `11010` avec seuil, les gains par graine sont de +1,008, +2,497 et −0,197 points. Ce dernier profil complète le contraste primaire dans le protocole de confirmation. [Bilan E15 détaillé](../results/e15_frozen/bilan.md).

**E16.** La moyenne des Q à sept actions perd 0,296 point face à E10d, avec une médiane des gains de −0,432 point et quatre paires gagnantes sur douze. Le drawdown baisse de 1,620 point, mais les frais augmentent de 0,195 USDT et le turnover de 3,038. Le vote à sept actions gagne 0,105 point en moyenne face à E10d avec deux fenêtres en gain et davantage de frais. À cinq actions, le vote réduit les commissions de 9,233 USDT face à E5d, avec un rendement inférieur et un drawdown supérieur. La moyenne des Q à cinq actions cumule davantage de transactions et la plus forte dispersion des rendements E16 (14,649 points d’écart-type).

## Comparaisons appariées avec chaque agent individuel

Gains nets moyens en points, ensemble moins membre sur les mêmes douze blocs.

| Ensemble | E5d | E9d | E13j | E10d | `11010` | `11000` |
|---|---:|---:|---:|---:|---:|---:|
| Cinq actions, vote | −0,150 | −1,446 | −3,509 | — | — | — |
| Cinq actions, moyenne des Q | −2,036 | −3,333 | −5,396 | — | — | — |
| Sept actions, vote | — | — | — | +0,105 | −0,409 | +1,127 |
| Sept actions, moyenne des Q | — | — | — | −0,296 | −0,809 | +0,727 |

Le trio à sept actions bat `11000` avec les deux méthodes, et reste derrière `11010`. Le trio à cinq actions obtient une moyenne inférieure à celle de chacun de ses membres. Les coûts, drawdowns et turnovers par membre figurent dans les [comparaisons E16](../results/e16_frozen/analysis/summary.csv).

## Stabilité interfenêtres et intergraines

Gains nets moyens en points face au témoin désigné avant la campagne, E5d pour cinq actions et E10d pour sept.

| Ensemble | V1 | V2 | V3 | V4 | Graine 42 | Graine 43 | Graine 44 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cinq actions, vote | +1,615 | +2,697 | −1,642 | −3,268 | −5,112 | +2,366 | +2,297 |
| Cinq actions, moyenne des Q | +1,338 | −1,138 | +1,989 | −10,334 | −5,760 | +1,985 | −2,335 |
| Sept actions, vote | −3,073 | +5,048 | −1,625 | +0,069 | +0,023 | +3,600 | −3,308 |
| Sept actions, moyenne des Q | −0,309 | +2,499 | −2,268 | −1,106 | −1,125 | +3,541 | −3,304 |

Dans la comparaison primaire, V2 est la seule fenêtre bénéficiaire. Les frais y baissent de 13,506 USDT et le turnover de 131,324, tandis qu’en V1 ils augmentent de 12,780 USDT et 126,906. Le drawdown diminue dans trois fenêtres et augmente de 0,431 point en V4. Le retrait descriptif de la graine 44 fait passer le gain net moyen de −0,296 à +1,208 point. La graine 44 déplace donc le résultat dans des sens opposés entre les comparaisons primaires E15 et E16. Les douze cellules et les trois graines sont toutes conservées pour les conclusions. [Par fenêtre](../results/e16_frozen/diagnostics/by_window.csv) · [Par graine](../results/e16_frozen/diagnostics/by_seed.csv) · [Graphique primaire](../results/e16_frozen/diagnostics/comparaison_primaire.png).

## Comparaisons descriptives avec les candidats E15

Les colonnes reprennent la politique primaire E15, celle retenue par le départage de la pire fenêtre et celle ayant la meilleure moyenne. Les valeurs sont des gains nets E16 moins E15 en points, appariés par marché et par graine. Les configurations de poids et les espaces d’actions peuvent différer entre colonnes. Ces comparaisons portent donc sur la politique complète.

| Ensemble | E5d combiné | `11010` seuil | E5d confirmation |
|---|---:|---:|---:|
| Cinq actions, vote | −1,758 | −2,791 | −4,723 |
| Cinq actions, moyenne des Q | −3,644 | −4,678 | −6,609 |
| Sept actions, vote | −0,478 | −1,512 | −3,443 |
| Sept actions, moyenne des Q | −0,878 | −1,912 | −3,843 |

Face à E5d combiné, l’ensemble primaire E16 réduit le drawdown de 4,432 points, avec 2,361 USDT de commissions et 20,771 de turnover supplémentaires. Face à `11010` filtré, il est en retrait sur les quatre mesures moyennes (−1,912 point de rendement, +0,145 point de drawdown, +4,804 USDT de frais, +48,030 de turnover). Les comparaisons détaillées permettent d’examiner l’amplitude des pertes même quand le décompte des victoires est favorable. [Résultats financiers](../results/e16_frozen/comparaison_e15/global.csv) · [Par fenêtre](../results/e16_frozen/comparaison_e15/fenetre.csv) · [Par graine](../results/e16_frozen/comparaison_e15/graine.csv).

## Décision proposée pour E14bis

Conserver E5d combiné contre son glouton comme comparaison primaire, ainsi que `11010` filtré et E10d comme comparaisons secondaires. E5d avec confirmation seule peut être évalué avec les mêmes poids. Sept nouvelles graines appariées permettront de mesurer la sensibilité à chaque initialisation, avec un contrôle systématique par retrait d’une graine. Les quatre fenêtres restent des marchés de développement déjà exploités.

Pour vérifier les empreintes des modèles, l’égalité des mesures archivées et les conclusions d’admissibilité, exécuter `uv run python -m studies.audit_frozen` avec les poids locaux. Cette commande lit les résultats des deux campagnes.
