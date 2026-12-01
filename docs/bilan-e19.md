# E19 · Bilan scientifique final v3.0.1

**Sur le mois officiel, E5d gagne 8,927 % contre 21,120 % pour le marché. Sur les quatre fenêtres internes, le résultat le mieux confirmé est l’économie de transactions obtenue en filtrant E5d.** Avec sept nouvelles graines, le filtre combiné améliore le rendement net de 3,400 points, IC bootstrap à 95 % [+1,737 ; +5,120], tout en conservant une perte absolue de 1,886 % en moyenne. E13j obtient le meilleur résultat individuel des agents étudiés sur la validation interne (+32,752 %), avec une forte dispersion. Ces chiffres répondent à trois questions différentes : résultat de remise, effet reproductible d’un changement de politique et meilleure cellule observée.

## Périmètre et comptage

Le registre part des journaux `training.csv` versionnés au commit `f3ce6335870f7d335c0e09d930e8f2ff48fffd5f`. Chaque identifiant de run est compté une fois, avec le dernier pas global vérifié contre la somme des longueurs d’épisode. Les essais courts et les six reproductions de contrôle E14 sont exclus. Deux entraînements délibérément distincts peuvent aboutir aux mêmes poids. Le registre mesure le calcul exécuté ; les témoins historiques réutilisés pour comparaison y gardent leur inscription d’origine.

| Bloc | Nouveaux entraînements | Interactions |
|---|---:|---:|
| B0–E7, sélection et robustesse | 102 | 8 160 000 |
| Entraînement final E5d gelé | 1 | 80 000 |
| E8–E12 | 384 | 30 720 000 |
| E13, stratégies, checkpoints et profondeur d’historique | 120 | 12 960 000 |
| E14, 384 cellules dont 72 témoins historiques | 312 | 24 960 000 |
| E15 et E16, politiques à poids gelés | 0 | 0 |
| E14bis, trois configurations sur sept nouvelles graines | 84 | 6 720 000 |
| E17, douze paires avec E10d | 12 | 960 000 |
| **Total** | **1 015** | **84 560 000** |

E15, E16 et E14bis produisent respectivement 144, 48 et 168 évaluations financières. Les 144 comparaisons E16 aux membres proviennent de 48 trajectoires d’ensemble. En E13i, Best et Last partagent le même entraînement. Le calendrier du gel (28 novembre 2026) et les dates du marché (UTC) sont deux chronologies distinctes. [Registre des 1 015 journaux](../results/e19/entrainements_uniques.csv) · [Frise des périodes](../results/e19/chronologie.png).

## Maxima et moyennes dans chaque protocole

Rendements nets en pourcentage. Une moyenne est équipondérée sur les cellules du protocole. Les maxima des ensembles et des filtres concernent leurs seules politiques candidates. Les méthodes retenues après exploration restent exposées au biais de sélection.

| Population | Meilleure moyenne observée | Meilleure cellule individuelle observée |
|---|---|---|
| Sélection initiale, V4, 3 graines, 19 configurations apprises | E5d **+2,063 %** | E1 **+7,980 %**, V4/44 |
| Robustesse initiale, V1–V4, 5 agents appris, 12 cellules chacun | E5d **+0,284 %** avec le CSV arrondi | E1 **+20,290 %**, V2/44 |
| Leviers E8–E13 et références communes, 12 cellules par politique | E13j **+3,645 %**, médiane **+0,161 %**, écart-type **15,263 points** | E13j **+32,752 %**, V3/44 |
| Factoriel E14, 32 configurations | `00001` = E13j **+3,645 %**. Parmi les 26 nouvelles combinaisons, `11010` **+1,824 %** | E13j **+32,752 %** réutilisé. Parmi les nouvelles combinaisons, `00111` **+29,832 %**, V3/43 |
| E15, filtres, graines 42–44 | E5d confirmation seule **+4,858 %** | Même politique **+23,973 %**, V1/44 |
| E16, ensembles, graines 42–44 | Vote à sept actions **+1,415 %** | Moyenne des Q à cinq actions **+27,735 %**, V2/43 |
| E14bis, graines 45–51, 28 cellules par politique | `11010` seuil **+1,287 %** | `11010` glouton **+19,751 %**, V2/51 |
| E17, Dueling seul, graines 42–44 | **−5,337 %** ; témoin E10d **+1,310 %** | Dueling **+1,157 %**, V4/44 ; témoin E10d **+9,738 %**, V2/44 |
| Officiel E5d, un mois, 10 épisodes | **+8,927 %** dans le CSV de remise | **+9,10 %** arrondi dans quatre épisodes (3, 7, 8 et 9) |

La position short constante réalise **+3,955 %** sur V1–V4, le cash **0 %**, buy & hold **−3,975 %** et la politique aléatoire **−7,812 %**. Les trois graines d’une position constante sur la même fenêtre reproduisent la même trajectoire. Les moyennes des phases E14bis et E17 portent sur des groupes de graines différents. Un classement commun par rendement mélangerait des populations et des questions expérimentales distinctes.

## Quels changements ont amélioré l’agent ?

**Architecture de départ et exploration.** Les positions cibles sont discrètes. DQN estime une valeur par position ; DDQN utilise le réseau en ligne pour choisir l’action et le réseau cible pour la valoriser. Dans la robustesse initiale, B0 (DQN) obtient −11,268 %, E1 (DDQN) −2,623 % et E5d +0,284 %. E5d maintient un plancher d’exploration de 0,10. Sur V4, les variantes de momentum (E2), de taux Adam (E3), de largeur (E4), de pénalité de turnover (E6) et la combinaison E7 ne dépassent pas la moyenne d’E5d. La sélection sur V4 et sa réutilisation dans la grille à quatre fenêtres limitent la portée de cette comparaison. [Tableau initial](../results/e19/T2_baselines.csv).

**Hyperparamètres, entrées et entraînement.** Le PER E8b descend à −7,013 % et coûte 29,489 USDT par épisode. Avec γ = 0,995, E9d monte à +1,581 % mais coûte 20,675 USDT, contre 12,836 pour E5d. Les sept positions d’E10d ramènent la dispersion à 3,711 points, le drawdown à 6,315 % et les commissions à 6,449 USDT. Une cible mise à jour toutes les 1 000 mises à jour (E11i) réduit encore les commissions à 4,395 USDT pour un rendement de −0,132 %. Les variables de volatilité d’E12d donnent +1,296 %, avec 52,909 USDT de commissions et 550,869 unités de turnover. L’action et les variables d’entrée peuvent donc donner des rendements moyens proches avec des coûts très différents. [Leviers et risques](../results/e19/T3_leviers.csv).

**Historique et choix du checkpoint.** Les variantes E13a–h ne dépassent pas strictement E5d en moyenne. E13g en reproduit le résultat. E13i Best (−9,198 %) recule face à Last (−6,163 %) dans son protocole de sélection. Les six mois glissants d’E13j procurent la meilleure moyenne gloutonne, mais son pire résultat atteint −15,632 % en V2/44 ; la même graine donne le maximum de +32,752 % en V3. Les douze cellules et la médiane de +0,161 % relativisent le record individuel.

**Interactions.** E14 active cinq facteurs binaires : A (γ), B (positions), C (volatilité), D (synchronisation cible) et E (profondeur d’historique). Les effets principaux moyens sur le rendement sont −2,108, +0,876, −1,039, −1,057 et −1,093 points, respectivement. L’interaction B×E vaut −2,492 points et C×D +2,571 points. Ces différences de différences sont moyennées sur les autres facteurs ; elles expliquent pourquoi la performance isolée d’un niveau se transpose mal à toute la grille. `11010` obtient +1,824 %, avec 5,145 % de drawdown et 4,911 USDT de frais. `10111` a une médiane plus élevée (+2,357 %) mais perd en moyenne 5,956 % sur sa pire fenêtre. [Classement et 15 effets](../results/e19/T4_factoriel.csv).

**Filtres et ensembles.** En E15, le combiné E5d gagne +1,608 point face au même poids glouton, mais perd 0,224 point après retrait de la graine 44. En E14bis, le gain atteint +3,400 points sur 28 paires, il reste positif dans 3 fenêtres sur 4 et pour 6 graines sur 7. Le minimum des sept retraits est de +2,681 points. Sur 1 000 USDT, le gain de 34,003 USDT se décompose en 24,048 de commissions évitées, 9,913 de détention et 0,042 d’intérêts. Le rendement du combiné reste −1,886 %, contre −5,286 % pour son glouton. La confirmation seule, première en E15, tombe à −4,808 %. Le seuil sur `11010` gagne +1,660 point contre son glouton ; face à E10d, son IC descriptif [−1,592 ; +6,207] traverse zéro. En E16, le vote à sept actions devance E10d de 0,105 point et la moyenne des Q perd 0,296 point malgré un drawdown inférieur de 1,620 point. Aucun ensemble ne satisfait les critères E16. [Contrastes et retraits](../results/e19/T5_decisions.csv) · [Règles de confirmation](protocole-e14bis-apres-e16.md).

**Tête Dueling.** À configuration et budget E10d identiques, ajouter 129 paramètres pour séparer valeur et avantages dégrade 11 des 12 paires. L’écart moyen de −6,647 points se retrouve dans les quatre moyennes par fenêtre et les trois moyennes par graine. Sur 66,474 USDT de déficit moyen, la détention représente 52,328, les commissions 14,107 et les intérêts 0,039. Le drawdown passe de 6,315 % à 8,796 %. [Douze paires et attribution](../results/e19/T6_dueling.csv).

## Résultat de remise et limites économiques

Le modèle E5d a été entraîné sur les données antérieures au 17 août 2026. Le mois officiel va du 17 août au 17 septembre 2026 exclu. Les dix lignes de l’enseignant comptent chacune 743 transitions, toutes positives en rendement et toutes derrière le marché. Le CSV donne **−12,193 points d’excès moyen**, avec 14,695 % de drawdown maximal moyen reconstruit pour E5d et 7,708 % pour le marché. En comptabilité exacte, +210,463 USDT de détention moins 121,165 USDT de commissions et 0,003 USDT d’effet des intérêts donnent +89,294 USDT par épisode. Le turnover atteint 1 093,713 fois la valeur courante, pour 474,9 changements de position. L’écart entre +8,927 % dans le CSV et +8,929 % en comptabilité provient de l’arrondi de chaque épisode avant la moyenne. [Dix épisodes, risque et coûts](../results/e19/T7_officiel.csv).

L’absence de slippage dans le simulateur, les commissions de 1 point de base et le remplacement des passifs d’intérêts par `gym-trading-env==0.3.5` limitent l’interprétation du rendement. La sensibilité historique **à notionnel constant** donne −39,54 % à 5 points de base ; la valorisation et les actions pourraient changer dans un rejeu dynamique. Les périodes internes partagent un instrument et ont été largement exploitées. Le bootstrap E14bis rééchantillonne des graines entières (10 000 tirages), donc mesure une incertitude entre initialisations à marché fixé. Les dix épisodes officiels partagent les mêmes prix. Les résultats disponibles ne démontrent pas de supériorité générale sur les stratégies simples. [Diagnostic et hypothèses de coûts](diagnostics.md).

## Sept tables et traçabilité

| Table | Lignes | Contenu et unité de lecture |
|---|---:|---|
| [T1 · Registre](../results/e19/T1_registre.csv) | 20 | Une ligne par famille, y compris le réentraînement final. Les évaluations renseignées ont un protocole explicite ; les cellules vides ne valent pas zéro. |
| [T2 · Baselines](../results/e19/T2_baselines.csv) | 32 | 19 configurations de sélection sur V4, 5 agents de robustesse et 4 règles simples données sur V4 puis sur V1–V4. Rendements du CSV historique arrondis par épisode. |
| [T3 · Leviers](../results/e19/T3_leviers.csv) | 44 | Une ligne par politique historique sur 12 blocs, E5d inclus. Rendement comptable exact, extrêmes identifiés, pire moyenne de fenêtre, drawdown, frais, intérêts, turnover, ratios horaires et dénominateurs. |
| [T4 · Factoriel](../results/e19/T4_factoriel.csv) | 47 | 32 configurations triées par moyenne, puis 5 effets principaux et 10 interactions. Sur les lignes d’effet, les colonnes financières représentent des différences. |
| [T5 · Décisions](../results/e19/T5_decisions.csv) | 48 | 12 comparaisons E15, 12 E16 contre membres, 12 E16 contre candidats E15, 6 politiques E14bis et 6 contrastes E14bis. Un ensemble peut donc figurer face à plusieurs références. |
| [T6 · Dueling](../results/e19/T6_dueling.csv) | 12 | Deux résultats et leur différence par couple fenêtre–graine. Les colonnes `control_` décrivent le témoin et `delta_` Dueling moins E10d. |
| [T7 · Officiel](../results/e19/T7_officiel.csv) | 10 | Six colonnes originales de remise conservées, jointes par épisode aux diagnostics de risque et de coût. Les rendements du CSV officiel sont des fractions ; les colonnes de drawdown sont en %. |

Dans T2–T5, `mean_pct`, `median_pct` et les extrêmes sont des pourcentages, `sd_pp` est l’écart-type échantillonnal en points. L’extrême désigne la première cellule en cas d’égalité et `n_max` précise le nombre d’ex æquo. Les commissions sont des coûts positifs en USDT et l’effet des intérêts est signé. Les différences appariées utilisent le même couple fenêtre–graine. Le double comptage des références présentes dans plusieurs diagnostics est contrôlé avant agrégation. Chaque ligne chiffrée renvoie à ses entrées ou à son registre par identifiant. [Sources, objets Git et SHA-256 canoniques](../results/e19/sources.csv) · [Six groupes de visuels](figures-e19.md).

## Reproduction et contrôle académique

Depuis la racine du dépôt avec l’historique Git disponible, `uv run python -m studies.synthesis_e19 --output <nouveau-dossier>` relit les CSV et JSON archivés, vérifie leurs objets Git et régénère les tableaux et les trois nouvelles figures. Les six figures reprises sont référencées à leur emplacement publié. La synthèse fonctionne sans poids expérimentaux et sans téléchargement de prix.

Un second calcul dans un dossier temporaire a reproduit à l’octet près les douze sorties (sept tables, deux registres et trois PNG). Les 357 tests passent, dont trois contrôles E19 du comptage, des quinze effets factoriels recalculés depuis les moyennes des cellules et de la remise officielle. Ruff et la compilation passent sur les trois répertoires Python. Les audits retrouvent 384 résultats E14, 144 épisodes E15, 48 épisodes E16, 84 poids et 168 épisodes E14bis ainsi que les douze paires E17. Le contrôle a résolu les 272 occurrences de liens vers des fichiers locaux dans les six documents Markdown de la v3.0 et ouvert les neuf PNG du catalogue. La route des bougies horaires est `GET /api/v3/klines`. [Binance Spot Market, section « Kline/Candlestick data »](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market).

Le notebook de l’enseignant demande une implémentation commune par binôme, une baseline issue du cours, des optimisations motivées, une comparaison et le CSV produit par son évaluateur sur le mois imposé. L’implémentation DQN/DDQN, les résultats initiaux, leurs limites et les optimisations sont documentés ci-dessus. L’audit statique de `evaluate_agent` relève deux affectations de `info` dans le notebook et de `_info` dans l’évaluateur gelé, après `env.reset()` et `env.step(action)`. Dans chaque version, ce nom compte deux écritures et zéro lecture. Après normalisation de ces deux occurrences, les arbres syntaxiques Python sont identiques. Les actions, les conditions d’arrêt, les récompenses, les rendements et les valeurs exportées en CSV sont donc calculés de la même façon. Les six fichiers de remise sont conformes au gel `10ce550`. Le barème réserve 25 % à l’implémentation, 50 % à l’optimisation et 25 % à la présentation. Le volet oral sera traité séparément. [Cadre académique](protocol.md) · [Inventaire v3.0](publication-v3.0.txt).
