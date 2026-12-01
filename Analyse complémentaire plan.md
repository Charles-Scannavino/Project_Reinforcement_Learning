# Analyse complémentaire plan

**État consolidé au 1er décembre 2026 · v3.0.1 · E19 clôturée.**

**Equipe : Charles Scannavino et Jonathan Bouniol.**

## Recommandations finales et choix des modèles

**E5d pour la remise.** Conserver le poids officiel et ses six artefacts gelés avant l’évaluation. E5d est le seul modèle appris évalué selon le protocole officiel. Sur les dix épisodes du même mois, il gagne +8,927 % contre +21,120 % pour le marché. L’écart est de −12,193 points, avec un drawdown maximal moyen de 14,695 % et 121,165 USDT de commissions moyennes.

**E13j pour le record expérimental.** Sur V3, graine 44, l’historique d’entraînement glissant de six mois produit le meilleur rendement individuel interne des agents appris : **+32,752251 %**. Le capital passe de 1 000 à **1 327,52 USDT**, tandis que le marché rend **−2,846 %** ; l’excès atteint **+35,598 points**. Sur les douze cellules, la moyenne de +3,645 % coexiste avec une médiane de +0,161 % et un écart-type de 15,263 points. Choisir le maximum parmi les essais donne une mesure trop optimiste pour estimer le rendement futur. Cette observation appartient à la validation interne ; la remise officielle porte exclusivement sur E5d. [Capital et diagnostics E13j](results/history_diagnostics/run_summary.csv) · [Marché et excès exacts de la cellule historique E14_00001, V3/44](results/combined_optimization/diagnostics/financial_runs.csv).

**E10d pour les futurs travaux.** Prendre pour référence ses sept positions cibles `[-1, -0.5, 0, 0.25, 0.5, 0.75, 1]`. Ses rendements moyens par fenêtre sont +2,067 %, +2,079 %, +0,706 % et +0,388 % de V1 à V4 sur les graines 42–44. Il combine une dispersion de 3,711 points, un drawdown moyen de 6,315 % et 6,449 USDT de commissions moyennes, pour +1,310 % de rendement moyen. E13j privilégie la moyenne au prix d’une dispersion supérieure ; E12d obtient une moyenne proche de celle d’E10d en dépensant 52,909 USDT de commissions. La stabilité d’E10d est empirique sur ces quatre périodes. Son rendement moyen de −1,365 % sur les graines 45–51 illustre sa sensibilité à l’initialisation.

**E14bis pour l’optimisation confirmée.** Conserver le filtre combiné appliqué à E5d. À poids identiques, le rendement passe de −5,286 % à −1,886 % et les commissions baissent de 24,048 USDT en moyenne. Le gain apparié est de **+3,400 points**, IC bootstrap à 95 % **[+1,737 ; +5,120]**, sur 28 paires (quatre fenêtres × sept nouvelles graines). Le gain reste positif après chacun des sept retraits individuels, avec un minimum de +2,681 points. Ces résultats confirment l’effet sur de nouvelles initialisations, à périodes de marché fixées.

### Comparaison finale des principaux candidats

Les colonnes de rendement et de drawdown sont en %, l’écart-type en points et les commissions en USDT pour 1 000 USDT initiaux. Le turnover cumule le notionnel échangé rapporté à la valeur courante du portefeuille. Frais, drawdown et turnover sont des moyennes par épisode. « 42–44 » désigne 12 cellules V1–V4, « 45–51 » en désigne 28. La ligne officielle utilise les rendements arrondis du CSV de remise et les diagnostics comptables des mêmes épisodes. Son écart-type décrit dix épisodes sur un seul mois. Les lignes de validation utilisent les rendements comptables.

| Candidat ou politique | Protocole | Maximum individuel | Moyenne | Médiane | Écart-type | Drawdown | Commissions | Turnover | Décision |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| E5d officiel | Remise, 10 épisodes | +9,100 | +8,927 | +9,085 | 0,516 | 14,695 | 121,165 | 1 093,713 | Remettre le modèle gelé |
| E5d glouton | Interne, 42–44 | +17,879 | +0,285 | +2,421 | 9,748 | 10,938 | 12,836 | 141,761 | Témoin à cinq actions |
| E9d | Interne, 42–44 | +20,235 | +1,581 | +1,646 | 8,397 | 9,341 | 20,675 | 199,533 | Retenir pour l’étude de γ |
| E10d | Interne, 42–44 | +9,738 | +1,310 | +1,209 | 3,711 | 6,315 | 6,449 | 62,927 | Référence future à sept actions |
| E12d | Interne, 42–44 | +12,165 | +1,296 | +2,352 | 9,173 | 11,681 | 52,909 | 550,869 | Documenter le coût des variables de volatilité |
| E13j | Interne, 42–44 | +32,752251 | +3,645 | +0,161 | 15,263 | 9,029 | 19,405 | 181,663 | Conserver le record interne |
| E14-11010 glouton | Factoriel, 42–44 | +18,171 | +1,824 | +0,490 | 6,659 | 5,145 | 4,911 | 49,541 | Meilleure moyenne des nouvelles combinaisons |
| E15 E5d combiné | Filtres, 42–44 | +15,635 | +1,893 | +3,083 | 8,673 | 9,127 | 4,282 | 45,193 | Candidat primaire soumis à confirmation |
| E15 E5d confirmation seule | Filtres, 42–44 | +23,973 | +4,858 | +2,630 | 8,935 | 9,097 | 5,690 | 57,357 | Meilleure moyenne E15, sensible à la graine 44 |
| E16 moyenne des Q à sept actions | Ensemble, 42–44 | +7,882 | +1,015 | +0,096 | 3,608 | 4,695 | 6,644 | 65,964 | Critères E16 non atteints |
| E14bis E5d glouton | Confirmation, 45–51 | +14,691 | −5,286 | −4,873 | 10,256 | 13,933 | 32,307 | 344,597 | Témoin primaire sur nouvelles graines |
| E14bis E5d combiné | Confirmation, 45–51 | +12,452 | −1,886 | −0,513 | 8,339 | 11,486 | 8,258 | 83,669 | Conserver l’effet relatif du filtre |
| E14bis 11010 seuil | Secondaire, 45–51 | +18,356 | +1,287 | +0,376 | 5,792 | 6,393 | 12,534 | 126,650 | Candidat secondaire |
| E17 Dueling DDQN | Architecture, 42–44 | +1,157 | −5,337 | −4,275 | 6,032 | 8,796 | 20,556 | 212,988 | Conserver E10d comme témoin, 11 défaites sur 12 |

Sources du tableau par protocole. [T3 · Agents individuels](results/e19/T3_leviers.csv) · [T4 · E14](results/e19/T4_factoriel.csv) · [T5 · E15, E16 et E14bis](results/e19/T5_decisions.csv) · [T6 · E17](results/e19/T6_dueling.csv) · [T7 · Remise officielle](results/e19/T7_officiel.csv). Les 32 configurations E14 et les 15 effets calculés complètent cette sélection dans le [bilan scientifique](docs/bilan-e19.md) et les [six groupes de figures](docs/figures-e19.md).

## Arbitrage après E17 · v2.24

L’ajout de la tête Dueling porte le nombre de paramètres de 18 439 à 18 568. Le rendement baisse dans 11 paires sur 12 et le drawdown moyen monte de 6,315 % à 8,796 %. Les commissions supplémentaires sont concentrées en V1, notamment sur la graine 44. En V2, le déficit de détention atteint 113,149 USDT par épisode. L’attribution comptable permet ainsi d’expliquer pourquoi une réduction des frais à elle seule laisserait l’essentiel du déficit moyen.

Pour la synthèse E19, conserver E10d comme référence à sept actions, le résultat négatif de Dueling et le gain relatif du filtre E5d confirmé en E14bis. Le tableau officiel portera sur le seul E5d gelé. [Douze paires E17](docs/bilan-e17.md) · [Tableaux, figures et minutage proposés pour E19](docs/plan-e19.md).

## Arbitrages après confirmation E14bis · v2.23

Le filtre combiné réduit les coûts et le drawdown d’E5d. Son gain relatif est positif sur six graines et trois fenêtres ; le minimum après retrait d’une graine est de +2,681 points. V4 apporte +9,916 points, V3 perd 0,935 point. La configuration 11010 avec seuil offre le seul rendement absolu moyen positif (+1,287 %) et le drawdown moyen le plus faible (6,393 %). Elle coûte davantage qu’E10d (+4,222 USDT de commissions) et son IC de gain sur E10d englobe zéro. La confirmation seule, première en moyenne en E15, affiche −4,808 % sur les nouvelles graines.

E17 pose une question distincte sur l’architecture. La proposition conserve E10d, ses douze témoins, ses fenêtres, ses graines et ses hyperparamètres. Elle ajoute une tête de valeur scalaire et centre les avantages sur les sept actions. Les résultats des 12 paires seront publiés avec les gains et pertes par fenêtre et par graine. Le lancement dépend d’une validation du propriétaire. [Comparaisons et limites](docs/bilan-e14bis.md) · [Protocole proposé](docs/protocole-e17.md).

Les sections historiques conservent les résultats et les décisions de leur époque.

## Sélection après E15 et E16 · v2.22

Aucun des quatre ensembles E16 ne satisfait ses critères d’admissibilité. L’ensemble primaire à sept actions, face à la politique `11010` avec seuil, perd 1,912 point de rendement, paie 4,804 USDT de commissions supplémentaires et augmente le drawdown de 0,145 point. En E15, le combiné E5d et le seuil seul sur `11010` présentent des profils de sensibilité différents selon la graine. Les douze comparaisons entre ensembles et candidats E15 sont détaillées dans le [bilan E15/E16](docs/bilan-e15-e16.md).

E14bis proposée conserverait ces deux politiques et E10d comme référence. Une seule comparaison primaire confronterait E5d combiné à E5d glouton sur les mêmes poids. Trois configurations, quatre fenêtres et sept nouvelles graines appariées donneraient 84 entraînements. Le critère de robustesse exigerait un gain positif après chacun des sept retraits individuels d’une graine. Le lancement dépend d’une décision distincte du propriétaire.

## Classement E14 et compromis financiers · v2.21

Les rangs suivent le rendement net moyen des douze couples fenêtre–graine. Les drawdowns et commissions sont des moyennes par trajectoire sur un portefeuille initial de 1 000 USDT. Le turnover cumule le notionnel échangé divisé à chaque ordre par la valeur du portefeuille avant transaction. La dernière colonne compte les fenêtres dont la moyenne des trois graines est positive.

| Rang | Code ABCDE | Rendement moyen (%) | Médiane (%) | Écart-type (pp) | Drawdown (%) | Frais (USDT) | Turnover | Fenêtres positives |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | `00001` · E13j | 3,645 | 0,161 | 15,263 | 9,029 | 19,405 | 181,663 | 3/4 |
| 2 | `11010` | 1,824 | 0,490 | 6,659 | 5,145 | 4,911 | 49,541 | 2/4 |
| 3 | `10111` | 1,805 | 2,357 | 7,467 | 9,230 | 9,911 | 99,890 | 3/4 |
| 4 | `10000` · E9d | 1,581 | 1,646 | 8,397 | 9,341 | 20,675 | 199,533 | 3/4 |
| 5 | `01000` · E10d | 1,310 | 1,209 | 3,711 | 6,315 | 6,449 | 62,927 | 4/4 |
| 6 | `00100` · E12d | 1,296 | 2,352 | 9,173 | 11,681 | 52,909 | 550,869 | 3/4 |
| 7 | `01001` | 1,262 | 0,523 | 8,278 | 8,626 | 3,066 | 30,154 | 1/4 |
| 8 | `01110` | 0,620 | 0,168 | 11,658 | 9,180 | 10,930 | 117,032 | 2/4 |
| 9 | `11000` | 0,288 | -0,538 | 4,072 | 5,464 | 19,263 | 195,396 | 2/4 |
| 10 | `00000` · E5d | 0,285 | 2,421 | 9,748 | 10,938 | 12,836 | 141,761 | 3/4 |
| 11 | `01010` | 0,109 | 0,006 | 4,425 | 5,985 | 14,275 | 144,369 | 3/4 |
| 12 | `00010` · E11i | -0,132 | -0,582 | 10,015 | 10,401 | 4,395 | 43,748 | 2/4 |
| 13 | `01100` | -0,134 | 0,022 | 4,742 | 6,662 | 6,084 | 60,713 | 2/4 |
| 14 | `00101` | -0,280 | -0,550 | 7,570 | 10,921 | 34,575 | 351,839 | 2/4 |
| 15 | `11100` | -0,450 | -0,060 | 6,139 | 7,041 | 2,327 | 23,140 | 2/4 |
| 16 | `01111` | -0,694 | -0,793 | 6,513 | 7,903 | 18,703 | 192,268 | 2/4 |
| 17 | `10110` | -1,341 | -0,208 | 14,082 | 13,118 | 28,247 | 288,866 | 1/4 |
| 18 | `01011` | -2,121 | -1,746 | 7,100 | 8,980 | 22,441 | 221,694 | 2/4 |
| 19 | `11001` | -2,429 | -1,574 | 7,335 | 9,568 | 31,564 | 325,078 | 1/4 |
| 20 | `01101` | -2,855 | -2,875 | 7,955 | 8,520 | 29,039 | 301,792 | 1/4 |
| 21 | `10101` | -2,878 | -3,574 | 7,626 | 12,257 | 21,338 | 221,746 | 1/4 |
| 22 | `00011` | -3,209 | 0,212 | 12,375 | 14,034 | 18,774 | 193,157 | 2/4 |
| 23 | `11011` | -3,257 | -2,360 | 7,405 | 9,832 | 17,733 | 173,930 | 1/4 |
| 24 | `00111` | -3,862 | -1,801 | 17,158 | 15,729 | 60,608 | 623,263 | 2/4 |
| 25 | `11110` | -3,945 | -3,612 | 6,299 | 8,236 | 16,019 | 168,862 | 0/4 |
| 26 | `11111` | -4,211 | -3,111 | 6,913 | 10,145 | 4,803 | 50,594 | 0/4 |
| 27 | `11101` | -4,787 | -2,949 | 7,232 | 10,648 | 32,723 | 335,900 | 1/4 |
| 28 | `00110` | -4,854 | -4,459 | 9,603 | 15,119 | 19,757 | 206,312 | 1/4 |
| 29 | `10001` | -5,656 | -4,304 | 9,506 | 15,333 | 31,237 | 328,182 | 0/4 |
| 30 | `10011` | -5,698 | -4,862 | 9,134 | 14,676 | 24,482 | 264,760 | 1/4 |
| 31 | `10010` | -5,969 | -0,299 | 15,814 | 15,656 | 41,146 | 473,543 | 2/4 |
| 32 | `10100` | -8,224 | -3,851 | 16,410 | 19,295 | 57,063 | 626,021 | 1/4 |

**Lecture financière.** Sur les 32 configurations, 11 ont un rendement moyen positif et 9 dépassent E5d. Le gain moyen d’E13j dépend beaucoup de V3 (+13,47 %). E10d est positif sur les quatre fenêtres et présente le plus faible écart-type du classement. `11010` réalise 23,15 USDT de résultat directionnel moyen, paie 4,91 USDT de commissions et conserve 18,24 USDT nets. Sa moyenne tombe à −0,45 % lorsque l’on retire sa meilleure fenêtre. Pour `10111`, ces montants sont de 27,97, 9,91 et 18,05 USDT, avec un rendement moyen de −5,96 % en V4. Les arrondis incluent un effet d’intérêt inférieur à 0,02 USDT pour ces deux candidats.

| Configuration | V1 | V2 | V3 | V4 | Graine 42 | Graine 43 | Graine 44 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `11010` | −2,17 | +8,63 | +0,87 | −0,04 | +3,22 | +1,91 | +0,34 |
| `10111` | +7,16 | +3,98 | +2,03 | −5,96 | +4,51 | −2,13 | +3,04 |

Les valeurs du tableau sont des rendements nets moyens en %. Face à E5d, `11010` gagne 1,54 point en moyenne et `10111` gagne 1,52 point, chacun sur 7 des 12 paires. Face à E10d, ces gains tombent à 0,51 et 0,49 point, avec respectivement 5 et 7 paires gagnantes. [Comparaisons aux six références](results/combined_optimization/diagnostics/paired_references.csv) · [Toutes les fenêtres](results/combined_optimization/diagnostics/financial_by_window.csv) · [Toutes les graines](results/combined_optimization/diagnostics/financial_by_seed.csv).

### Effets factoriels

Chaque bit active successivement A (γ de 0,99 à 0,995), B (de cinq positions avec levier à sept sans levier long), C (ajout de la volatilité), D (synchronisation cible de 250 à 1 000 mises à jour) et E (historique expansif remplacé par six mois glissants). Les effets principaux sont les écarts moyens entre niveaux. Les interactions d’ordre deux sont des différences de différences, moyennées sur les autres facteurs et les douze blocs.

| Facteur | A | B | C | D | E |
|---|---:|---:|---:|---:|---:|
| Effet sur le rendement net (pp) | −2,108 | +0,876 | −1,039 | −1,057 | −1,093 |

| Interaction | AB | AC | AD | AE | BC | BD | BE | CD | CE | DE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Contraste (pp) | +0,600 | +0,900 | +2,554 | −0,533 | −1,282 | +1,143 | −2,492 | +2,571 | +2,004 | +0,296 |

B réduit le drawdown moyen de 4,91 points, les frais de 13,56 USDT et le turnover de 146,36. Cet effet associe deux changements, la granularité des positions et la suppression du levier long. L’effet moyen négatif de D coexiste avec des interactions positives avec C et A. L’empilement des cinq facteurs produit −4,21 % en moyenne. Ces observations décrivent les quatre fenêtres déjà exploitées. [Contrastes financiers détaillés](results/combined_optimization/diagnostics/factor_effects_financial.csv).

## Suite expérimentale après E14

Les quatre fenêtres de développement V1–V4 ont déjà servi à la sélection. Les comparaisons sont appariées par fenêtre et graine. Le test officiel reste réservé au protocole de l’enseignant. Chaque campagne nécessite un accord distinct.

| Phase | Question et protocole proposé | Budget envisagé |
|---|---|---|
| E15 | Pour E5d, E10d, `10111` et `11010`, comparer trois filtres à la politique gloutonne archivée. Seuil relatif de 0,10 sur l’avantage Q de changer de position, confirmation de la même action pendant deux bougies, puis combinaison des deux. | 144 nouvelles trajectoires internes, 48 témoins E14 réutilisés, zéro entraînement. |
| E16 | Deux trios de modèles d’une même graine avec observations et positions ordonnées identiques. Cinq actions pour E5d/E9d/E13j, sept actions pour E10d/`11010`/`11000`. Comparer vote à poids égaux et moyenne des Q normalisées dans chaque état à chacun des trois membres. | 48 trajectoires, six configurations individuelles déjà mesurées, zéro entraînement. |
| E14bis | Après E15/E16, figer une politique primaire complète, son témoin E5d, les membres distincts à entraîner et leurs empreintes de protocole. Sept nouvelles graines appariées (45–51) sur V1–V4. | 28 entraînements par configuration de poids unique. Quatre configurations représenteraient 112 entraînements, 8,96 M d’interactions et environ 31–32 min séquentielles hors analyse. |
| E19 | Préparer la synthèse scientifique et la soutenance de dix minutes après la confirmation. | E17 et E18 reportées. |

**Critères E15.** Comparaison primaire proposée sur E5d avec seuil et confirmation combinés. Pour retenir une politique, exiger un gain moyen net positif, au moins trois fenêtres en gain apparié, des frais et un turnover moyens strictement inférieurs, et un drawdown moyen au plus égal au témoin. En cas de choix entre candidats admissibles, priorité au gain de la pire fenêtre, puis au gain médian apparié. Publier aussi l’exposition, les faillites et toutes les configurations essayées. L’absence de candidat admissible est un résultat possible.

**Critères E16.** Comparaison primaire proposée entre la moyenne des Q normalisées du trio à sept actions et E10d. Exiger les mêmes conditions face à cette référence et publier également les comparaisons appariées aux deux autres membres. Pour le trio à cinq actions, la référence fixée est E5d. L’état courant est celui du portefeuille commun. En cas d’égalité, garder la position en cours si elle est en tête, sinon choisir le premier indice en tête. Les groupes conservent le même ordre de positions, le même jeu de caractéristiques et la même graine pour leurs trois membres.

**Confirmation et ressources.** Pour E14bis, figer avant les entraînements la politique primaire et les critères de réussite. Proposition contre E5d sur rendement net moyen équipondéré par fenêtre : borne inférieure positive de l’intervalle bootstrap percentile à 95 % sur les sept graines entières (10 000 tirages, graine 20261201), gain dans au moins trois fenêtres, frais et drawdown moyens au plus égaux à E5d. L’intervalle décrit l’incertitude entre graines sur ces quatre périodes. Le [premier plan E14bis](results/combined_confirmation/protocole.json) reste archivé comme proposition antérieure à E15/E16. Pour le benchmark CPU, comparer 1, 2 et 4 processus sur charges identiques et isolées avec un thread par processus, contrôler mémoire disponible, débit global, poids, métriques et absence de collision. Un seul agrégateur publie les résultats. Le nombre de travailleurs dépendra des mesures et du contrôle de reproductibilité.

## E13i - Checkpoint selection (v2.19)

> Synthèse historique au 30 novembre 2026. Les compteurs et les prochaines étapes de cette section correspondent à la version v2.19.

Date : 30 novembre 2026.

**Equipe : Charles Scannavino et Jonathan Bouniol.**

### Protocole et validation

- 12 nouveaux entrainements complets.
- 960 000 interactions d'apprentissage.
- 237 012 mises a jour de l'optimiseur.
- 96 checkpoints candidats.
- 24 politiques Best/Last comparees.
- 17 544 decisions de validation.
- Duree totale : 229.0929412 secondes.
- 321 tests de regression reussis.
- Ruff : aucune erreur.
- Empreintes SHA-256 et poids controles.
- Reproductibilite exacte du smoke test V4.
- Separation chronologique stricte des periodes.
- Aucun nouvel usage du test officiel.

### Resultats globaux

| Indicateur | Best | Last |
|---|---:|---:|
| Rendement moyen (%) | -9.198331 | -6.163329 |
| Ecart-type (%) | 13.218242 | 9.963967 |
| Pire rendement (%) | -34.713919 | -28.828443 |
| Meilleur rendement (%) | 2.396800 | 2.131841 |
| Maximum drawdown (%) | 17.235200 | 12.558732 |
| Checkpoint moyen | 48333.333333 | 80000.000000 |
| Changements d'action (%) | 16.470850 | 19.803797 |
| Turnover moyen | 251.667519 | 242.245287 |

### Gains apparies

- Victoires Best : 3/12.
- Victoires Last : 6/12.
- Egalites : 3/12.
- Gain moyen Best - Last : -3.035003 pp.

| Fenetre | Seed | Best (%) | Last (%) | Gain (pp) |
|---|---:|---:|---:|---:|
| V1 | 42 | -3.745947 | -3.745947 | +0.000000 |
| V1 | 43 | -1.306340 | +2.131841 | -3.438180 |
| V1 | 44 | -2.205068 | +1.491350 | -3.696417 |
| V2 | 42 | -34.713919 | -7.817537 | -26.896382 |
| V2 | 43 | -31.930139 | -16.110009 | -15.820130 |
| V2 | 44 | -22.649481 | -28.828443 | +6.178961 |
| V3 | 42 | -1.369584 | -1.531724 | +0.162140 |
| V3 | 43 | +0.243518 | +0.243518 | +0.000000 |
| V3 | 44 | +2.396800 | -18.662648 | +21.059449 |
| V4 | 42 | -12.234861 | +1.532925 | -13.767787 |
| V4 | 43 | -4.397881 | -4.397881 | +0.000000 |
| V4 | 44 | +1.532925 | +1.734610 | -0.201684 |

### Rendements moyens par fenetre

| Fenetre | Best (%) | Last (%) |
|---|---:|---:|
| V1 | -2.419118 | -0.040919 |
| V2 | -29.764513 | -17.585330 |
| V3 | +0.423578 | -6.650285 |
| V4 | -5.033272 | -0.376782 |

### Frequence de selection

| Checkpoint | Nombre de selections |
|---:|---:|
| 10000 | 0 |
| 20000 | 2 |
| 30000 | 3 |
| 40000 | 2 |
| 50000 | 0 |
| 60000 | 1 |
| 70000 | 1 |
| 80000 | 3 |

### Conclusions scientifiques

- Best degrade le rendement moyen et le drawdown.
- La selection sur un mois ne garantit pas la generalisation sur le mois suivant.
- Conserver Last a 80 000 interactions pour E14.
- E13i utilise un historique raccourci d'un mois.
- Ne pas confondre effet de selection et effet de la duree de l'historique.
- Le protocole realise toujours 80 000 interactions : il ne s'agit pas d'un early stopping effectif.
- Les conclusions restent descriptives.

### Etat consolide du projet

- 60 configurations et protocoles experimentaux.
- 595 entrainements complets.
- 594 entrainements experimentaux et 1 officiel.
- 50 960 000 interactions hors smoke tests.
- 321 tests reussis.
- 159 graphiques publies.
- E13i compte comme un protocole, pas deux entrainements.

### Performances de reference

- E5d officiel : +8.927 %.
- Marche officiel : +21.12 %.
- E5d V1-V4 : +0.284889 %.
- E9d : +1.581481 %.
- E10d : +1.310276 %.
- E12d : +1.295719 %.
- E9d reste le meilleur rendement exploratoire parmi les candidats E8-E13 testes.
- E10d reste le meilleur compromis empirique parmi les candidats identifies.
- Les artefacts officiels restent figes.

### Point de reprise - 1er decembre 2026

- E13a-h : experiences et diagnostics termines.
- E13i : entrainements et controles termines.
- E13i : diagnostics financiers, CSV de synthese et graphiques encore a produire.
- Comparer les poids Last avec E5d de la fenetre precedente pour V2-V4.
- E13j : historique de six mois.
- E13k : historique etendu si les donnees et les consignes l'autorisent.
- E14 : combinaisons controlees de gamma, espace d'actions, volatilite et reseau cible.
- E13a : bootstrap sur troncature, piste secondaire.
- Ne pas reutiliser la periode officielle pour selectionner les agents.

### Reproductibilite

Les poids experimentaux restent locaux dans models/.
Ils doivent etre conserves pour les diagnostics.
Les notebooks, donnees brutes et smoke tests restent exclus des commits.

---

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

---

**30 novembre 2026 - Version 2.16 - E12 terminee**

## Statut et séparation scientifique

Le modèle officiel DDQN E5d, graine 42, est figé au commit scientifique `10ce550`, avec le CSV `eval/evaluation_results.csv` publié avant ces travaux. Rendement officiel +8,927 %, marché +21,12 %, excès -12,193 points. Ne pas modifier ses poids, sa configuration, sa période ni le CSV officiel. Les nouvelles expériences sont exploratoires et postérieures au test officiel. Aucun classement de nouvelles configurations à partir des performances de cette période. L'énoncé demande un ou deux algorithmes pour le projet évalué ; les autres algorithmes sont des comparaisons facultatives, non des bonus de note garantis.

## 6E — Diagnostic du modèle figé

Première implémentation : `src/analyze_final.py`, `src/plot_experiments.py`, `tests/test_analysis.py`. Les diagnostics V4 et officiel sont validés et publiés : 58 tests, Ruff conforme, 10 CSV et 18 PNG. Les résultats détaillés et l'inspection des coûts figurent ci-dessous. Tester d'abord V4 (désormais dans le réentraînement final) ; ensuite reproduire uniquement le modèle officiel figé pour comprendre ses décisions, jamais pour sélectionner des modèles. Vérifier la concordance des six colonnes avec les fichiers publiés, 743 transitions par épisode, les poids et les données originales inchangés. Les dix épisodes rejouent les mêmes prix.

```bash
uv run ruff format src/analyze_final.py src/plot_experiments.py tests/test_analysis.py
uv run ruff check src tests
uv run python -m pytest -q
uv run python -m src.analyze_final --period V4
uv run python -m src.plot_experiments
uv run python -m src.plot_experiments --period V4
# Only after the V4 checks succeed:
uv run python -m src.analyze_final --period official
uv run python -m src.plot_experiments --period official
```

Les sorties sont distinctes sous `results/analysis/{V4,official}/` et `figures/`, sans écrasement. Historique : une ligne de reset (action -1, non comptée) et 743 décisions par épisode. Exposition réelle au début de chaque heure ; position cible choisie par l'agent. Risque : rendements simples horaires, volatilité échantillonnale, Sharpe/Sortino non annualisés (taux sans risque nul), drawdown maximal positif ; ratios indéfinis laissés manquants. Les variations absolues de position cible sont un proxy, pas un turnover monétaire. Décomposition des frais et intérêts à instrumenter et vérifier séparément ; ne pas inventer de frais cumulés à partir des seules positions. Test de reproductibilité sur installation propre encore à faire.

## Phase 8 — Extensions DDQN (propositions à mettre en œuvre)

| Famille | Configurations exploratoires | Contrôle |
|---|---|---|
| E8 | PER alpha 0,3 / 0,6 / 1, beta 0,4 vers 1, priorités TD + epsilon, IS pondérée | E5d uniforme, alpha=0 comme contrôle fonctionnel |
| E9 | Gamma 0,90 / 0,95 / 0,98 / 0,995 | 0,99 |
| E10 | [-1,0,1] ; [0,0.5,1] ; [-1,-0.5,0,0.5,1] ; [-1,-0.5,0,0.25,0.5,0.75,1] | [-1,0,0.5,1,2] |
| E11 | Replay 10k/25k/100k ; batch 32/128/256 ; cible 100/500/1000 ; fréquence 1/8 | 50k, 64, 250, 4 |
| E12 | Variables causales : moyennes mobiles, volatilité, RSI, ratios, retards, volume, MACD, historique | Base et momentum E2 |
| E13 | 6 mois / 2 ans (si données antérieures disponibles), départs aléatoires, position initiale aléatoire, budgets 40k/160k/320k, checkpoints, terminaison vs troncature | E5d et budget 80k |

Réaliser une famille à la fois avec tests, smoke, comparaison et documentation. Pour PER : échantillonnage pondéré avec remise, nouvelles transitions à priorité maximale, poids IS normalisés, correction après calcul TD, gérer les indices répétés. Pour l'espace d'actions : ne pas coder en dur les indices des baselines, pénalités et dimensions ; distinguer références communes et actions disponibles. Pour la troncature : ne jamais utiliser l'observation du reset comme état suivant de la dernière transition.

## Phase 9 — Autres algorithmes du cours (extensions exploratoires)

- TD1 et TD2 : Q-learning et SARSA tabulaires sur états discrétisés avec bornes calibrées exclusivement sur l'entraînement ; simple Q-network sans replay/cible comme référence d'ablation.
- TD4 : REINFORCE, retours Monte Carlo et log-probabilités.
- TD5 : A2C, critic, GAE, entropie.
- TD6 : PPO discret, ratio d'importance, clipped objective, GAE, plusieurs epochs sur rollouts frais.
- TD7 : BC (imitation, pas un algorithme RL à proprement parler), IQL et CQL sur un dataset de transitions construit exclusivement sur la période d'entraînement avec une politique de collecte définie à l'avance. Les bougies OHLCV seules ne forment pas un dataset offline RL. Contrôler couverture des actions et distribution des états, même dataset et budget d'updates pour BC/CQL/IQL. Étudier mélange de politiques de collecte sans expert utilisant des données futures.

## Protocole commun

Conserver les résultats officiels et historiques. Les nouveaux entraînements n'accèdent jamais à `evaluation.pkl`. Utiliser V1–V4 uniquement pour comparaisons rétrospectives ; ce ne sont pas des tests indépendants. Enregistrer graines 42/43/44, budgets d'interactions et nombre de mises à jour, hyperparamètres, coûts identiques, rendements, dispersion, horizons, risques et changements de position. Contrôles par famille, puis robustesse sur fenêtres communes. Définir avant exécution les critères de comparaison et les cas d'arrêt anticipé ; ne pas écarter les résultats négatifs. Les budgets doivent tenir compte des différences on-policy/off-policy et de la collecte offline. Une nouvelle évaluation indépendante après toute sélection additionnelle requiert une période appropriée et l'accord de l'enseignant pour une éventuelle modification de la remise.

E8 a E11 sont terminees experimentalement. E12, E13 et la phase 9 restent des propositions de recherche.

## Phase 6E — Diagnostic approfondi du modèle figé (28 novembre 2026)

**Statut : diagnostics et analyse des coûts V4 et officielle réalisés et publiés ; reproductibilité alors à vérifier (validée depuis en 6E.6).** Branche `phase-6e-deep-analysis` issue du commit officiel `10ce550`. Le modèle E5d, sa configuration, les poids et le CSV officiel restent inchangés. Les scripts `src/analyze_final.py`, `src/plot_experiments.py` et `tests/test_analysis.py` sont publiés au jalon `6ee3ac6` ; formatage local réussi, Ruff conforme, 58 tests réussis en 2,27 s au dernier contrôle (52 historiques + 6 nouveaux). Aucun nouvel entraînement ; cumul inchangé de 103 entraînements et 8 240 000 interactions hors smoke tests.

La reproduction V4 correspond au CSV du contrôle technique initial, avec dix épisodes complets de 743 décisions, soit 7 430 décisions et 7 440 observations de trajectoire vérifiées localement (reset inclus). Les contrôles du script confirment les poids et le CSV source inchangés. Cinq CSV et 14 PNG V4 sont publiés au commit `5edf754` : dix graphiques expérimentaux et quatre graphiques V4. Le diagnostic officiel est publié au commit `0b96f40`.

| Indicateur (moyenne des 10 épisodes) | DDQN final | Marché |
|---|---:|---:|
| Rendement cumulé non arrondi par épisode, moyenne (%) | -14,0527 | -1,5434 |
| Maximum Drawdown (%) | 14,6178 | 6,4517 |
| Volatilité horaire (%) | 0,36105 | 0,27111 |
| Sharpe horaire (rf=0) | -0,05464 | -0,00637 |
| Sortino horaire (rf=0) | -0,07120 | -0,00892 |

Moyennes recalculées depuis les CSV de synthèse publiés sur GitHub. Les rendements du CSV enseignant sont arrondis à deux décimales de pourcentage par épisode. V4 est incluse dans le réentraînement final ; diagnostic rétrospectif in-sample, pas une validation indépendante. Dix épisodes sur les mêmes prix, pas dix marchés indépendants.

| Position cible | Décisions | Fréquence (%) |
|---|---:|---:|
| Short -100 % | 4 449 | 59,8789 |
| Cash | 0 | 0 |
| Long +50 % | 0 | 0 |
| Long +100 % | 1 800 | 24,2261 |
| Long +200 % | 1 181 | 15,8950 |

L'agent change de position 5 661 fois sur 7 430 décisions (76,1911 %, 566,1 par épisode, transition initiale comprise). Position cible moyenne -3,8627 %, exposition réelle nette moyenne au début de l'heure -4,0085 %, exposition réelle absolue moyenne 115,8421 %. Somme moyenne des variations absolues de position cible : 1 335,5 (unités de ratio de position). Ce proxy n'est ni le turnover monétaire ni un montant de frais. Drawdown environ 2,27 fois celui du marché et volatilité environ 33 % supérieure. L'agent n'utilise jamais Cash ni Long +50 % sur V4 ; l'exposition nette proche de zéro masque de fortes expositions opposées. Les coûts et mauvais choix directionnels sont des hypothèses à investiguer, pas des causes démontrées. Les fréquences des dix épisodes ne constituent pas des observations indépendantes.

### Diagnostic comparatif publié — V4 et période officielle

Les scripts formatés et le diagnostic V4 sont publiés au commit `5edf754` ; le diagnostic officiel au commit `0b96f40`. Dernier contrôle local : Ruff conforme, 58 tests réussis en 2,27 s. 10 CSV et 18 PNG publiés (10 graphiques expérimentaux, 4 V4, 4 officiels), 14 860 décisions et 14 880 observations de trajectoire (resets inclus) sur 20 épisodes. Les deux évaluations d'origine ont été reproduites, les poids et le CSV officiel sont inchangés. Les statistiques des petits CSV de synthèse ont été recalculées indépendamment sur GitHub ; le CSV officiel reproduit est textuellement identique au CSV de remise. Les tailles et chemins des grands historiques et des figures sont contrôlés via Git ; les trajectoires intégrales et les images binaires n'ont pas été réexécutées ou inspectées indépendamment à distance.

| Indicateur (moyenne par épisode) | DDQN V4 | Marché V4 | DDQN officiel | Marché officiel |
|---|---:|---:|---:|---:|
| Rendement CSV enseignant (%) | -14,053 | -1,54 | +8,927 | +21,12 |
| Rendement non arrondi (%) | -14,052728 | -1,543374 | +8,929440 | +21,120454 |
| Maximum Drawdown (%) | 14,617851 | 6,451723 | 14,694745 | 7,707820 |
| Volatilité horaire (%) | 0,361048 | 0,271112 | 0,649798 | 0,448260 |
| Sharpe horaire, rf=0 | -0,054641 | -0,006368 | 0,020895 | 0,059765 |
| Sortino horaire, rf=0 | -0,071201 | -0,008916 | 0,038535 | 0,100990 |

Les différences entre rendements arrondis et non arrondis proviennent de l'arrondi des métriques du notebook, pas d'une modification du modèle. Ratios horaires non annualisés. Les 10 épisodes d'une période rejouent les mêmes prix ; V4 est désormais in-sample. Sur les deux périodes, le DDQN présente davantage de drawdown et de volatilité que le marché, et de moins bons ratios ajustés du risque. Sur la période officielle, drawdown environ 1,91 fois supérieur, volatilité environ 45 % supérieure, sous-performance officielle -12,193 points malgré un rendement positif.

| Position cible | V4 (nombre) | Officielle (nombre) | Officielle (%) |
|---|---:|---:|---:|
| Short -100 % | 4 449 | 4 950 | 66,621803 |
| Cash | 0 | 0 | 0 |
| Long +50 % | 0 | 0 | 0 |
| Long +100 % | 1 800 | 1 640 | 22,072678 |
| Long +200 % | 1 181 | 840 | 11,305518 |

| Comportement | V4 | Officielle |
|---|---:|---:|
| Changements par épisode | 566,1 | 474,9 |
| Fréquence des changements (%) | 76,191117 | 63,916555 |
| Exposition cible nette moyenne (%) | -3,862719 | -21,938089 |
| Exposition réelle nette moyenne (%) | -4,008483 | -21,900177 |
| Exposition réelle absolue moyenne (%) | 115,842107 | 111,458439 |
| Somme moyenne des variations absolues de position cible | 1 335,5 | 1 093,9 |

Les variations de position cible ne mesurent pas le volume monétaire. L'agent n'utilise ni Cash ni Long +50 %, avec une préférence pour le Short même sur un marché globalement haussier. Cela motive l'analyse des coûts et du comportement directionnel sans en démontrer la causalité. Les comptes d'actions sont identiques entre les dix épisodes officiels ; l'identité des séquences complètes n'est pas déduite des seuls comptes.

**Résultats et graphiques :** [diagnostic V4](results/analysis/V4/), [diagnostic officiel](results/analysis/official/), [graphiques expérimentaux](figures/experiments/), [graphiques V4](figures/V4/), [graphiques officiels](figures/official/). Le CSV officiel de remise, la configuration et les poids restent ceux de `10ce550`. Les travaux ultérieurs sont des diagnostics ou des expériences exploratoires post-test, non une nouvelle sélection officielle.

### Phase 6E.5 — Inspection des coûts (historique de préparation, 28 novembre)

Le journal du 28 novembre confirme l'inspection du code installé de Gym Trading Env 0.3.5. Le portefeuille initial vaut 1 000 unités de devise. `TradingEnv._take_action` ne déclenche une transaction que si la position cible change. La transaction intervient au prix courant, puis l'environnement avance d'une heure, traite les éventuels ordres limites (non utilisés par notre agent), met à jour les intérêts et valorise le portefeuille. `Portfolio.valorisation(p)` vaut `(asset - interest_asset) * p + fiat - interest_fiat`. Les actifs et la monnaie peuvent être négatifs pour représenter les emprunts.

- Frais : taux 0,0001 (0,01 %). `trade_to_position` règle éventuellement une fraction des intérêts avant de calculer la quantité échangée, applique une correction de quantité selon le sens du trade, puis prélève la commission en actif à l'achat ou en devise à la vente. La perte de valorisation juste avant/après la transaction au même prix permet de mesurer les frais ; le notionnel brut doit être calculé sur la quantité échangée avant commission, distincte des remboursements d'intérêts.
- Intérêts : taux 0,000003 par heure (0,0003 %). `update_interest` affecte (et n'additionne pas) `max(0, -asset) * taux` et `max(0, -fiat) * taux` aux deux passifs d'intérêts. Attention : cette sémantique de la version installée n'est pas une accumulation conventionnelle de tous les intérêts horaires. Distinguer passifs renouvelés, remboursements effectivement réalisés, variation nette de passifs et valorisation au prix courant ; ne pas sommer naïvement les passifs comme des frais payés.
- Prochaine implémentation : instrumenter les opérations réelles du portefeuille sans modifier ses règles. Pour chaque heure, mesurer la commission par différence de valorisation au prix de transaction, puis le P&L de détention avec les quantités nettes après transaction au changement de prix, enfin l'effet de la mise à jour des intérêts au nouveau prix. Réconcilier ces composantes avec la variation exacte de valorisation, avec tolérance numérique. Le turnover sera défini comme le notionnel brut échangé rapporté à la valorisation avant trade (somme par épisode), en distinguant remboursements et trades. Tester achat, vente, short, levier, absence de transaction, réduction de dette, mise à jour répétée et cas de frais nuls.
- Prévoir `src/analyze_costs.py`, `tests/test_costs.py`, historiques de transactions, réconciliation et graphiques dans un dossier séparé. Vérifier d'abord V4 puis rejouer seulement le modèle officiel figé ; ne pas modifier le modèle, l'évaluateur ou le CSV de remise. Aucune mesure chiffrée des frais/turnover exacts n'est encore disponible. Ne pas attribuer la sous-performance aux seuls coûts avant réconciliation.

### Phase 6E.5 — Coûts et turnover : analyse réalisée et publiée (29 novembre 2026)

Reconstruction déterministe des opérations de `TargetPortfolio` (Gym Trading Env 0.3.5), à partir des trajectoires déjà publiées, sans réentraîner ni relancer l'agent. `src/analyze_costs.py` mesure la commission au prix d'exécution, le notionnel brut hors remboursement, le P&L de détention et l'effet de la mise à jour des passifs ; `tests/test_costs.py` couvre sept cas (achats, ventes, short, levier, détention, frais nuls, remplacement et remboursement des intérêts). Chaque transition vérifie valorisation, position réelle et récompense historique. Identité comptable : variation de valeur = P&L de détention - commissions + effet net des intérêts. Contrôles locaux : 14 860 transitions, 20 épisodes, 10 410 changements, erreur de réconciliation affichée nulle. Poids, configuration et CSV de remise inchangés. Dernier contrôle Ruff conforme, 65 tests réussis en 2,28 s.

| Moyenne par épisode (USDT simulés, sauf indication) | V4 | Officielle |
|---|---:|---:|
| Capital initial | 1000 | 1000 |
| Capital final | 859,472722 | 1089,294398 |
| Rendement non arrondi (%) | -14,052728 | +8,929440 |
| Commissions | 126,478217 | 121,165131 |
| Commissions / capital initial (%) | 12,647822 | 12,116513 |
| Notionnel brut cumulé | 1264782,169141 | 1211651,305972 |
| Turnover cumulé (sans unité) | 1335,441337 | 1093,712632 |
| Intérêts remboursés mesurés | 0 | 0 |
| Effet net des intérêts | -0,002518494 | -0,003124112 |
| P&L de détention | -14,046542 | +210,462653 |
| P&L net | -140,527278 | +89,294398 |
| Changements de position | 566,1 | 474,9 |
| Erreur maximale de réconciliation | 0 | 0 |

Statistiques recalculées sur les deux CSV de synthèse distants (10 lignes chacun). Les deux grands historiques et quatre PNG sont présents ; leurs tailles sont vérifiées, pas leur contenu binaire intégral à distance. Les commissions représentent 90,0 % de la perte nette V4, 57,57 % des gains de détention officiels et environ 99,39 % de l'écart comptable au marché officiel non arrondi (+21,120454 %). Le turnover diminue de 18,1 % entre les périodes mais reste élevé. Le P&L de détention est calculé sur la trajectoire réellement soumise aux coûts ; ce n'est pas un scénario sans frais ni une démonstration causale. Les intérêts nuls remboursés ne signifient pas absence d'emprunt ; la bibliothèque remplace les passifs. Le CSV enseignant conserve +8,927 %, marché +21,12 %, écart -12,193 points. V4 est in-sample pour le modèle final ; dix épisodes d'une période ne sont pas dix marchés indépendants.

Publication : V4 `adfd75b` (quatre fichiers), officiel et graphiques `f39020e` (sept fichiers). Incident : le script graphique n'avait pas été créé lors du premier essai (os error 2 / No module named src.plot_costs) ; création, formatage, génération des quatre PNG puis publication réussis. Les 480 fichiers historiques sont inchangés avant la mise à jour documentaire. Les graphiques transmis ont été examinés visuellement ; le sixième épisode est moins performant dans les deux périodes, les commissions progressent presque continuellement. Les axes des graphiques par épisode diffèrent entre périodes, et les intérêts nets très faibles ne sont pas affichés séparément dans ce graphique ; la cascade les inclut.

**Livrables :** [coûts V4](results/cost_analysis/V4/), [coûts officiels](results/cost_analysis/official/), [quatre graphiques](figures/cost_analysis/). Total : 14 CSV de diagnostic et 22 PNG, 65 tests, 103 entraînements et 8 240 000 interactions hors smoke tests.

**Jalon historique — 6E.6 (terminé depuis) :** installation propre avec dépendances verrouillées et données préparées, contrôle des 65 tests, reproduction du CSV figé dans un espace distinct sans écraser le livrable. Vérifier la procédure de préparation des données et signaler toute dépendance réseau ou plateforme. Ensuite E8 PER, E9 gamma, E10 positions, E11 replay/cible, E12 features, E13 entraînement et autres algorithmes : travaux exploratoires, sans nouvelle sélection sur la période officielle. Les diagnostics motivent aussi une étude ciblée de la maîtrise des coûts, sans garantir qu'une pénalité ou PER améliore les rendements. Soutenance et remise restent à préparer.

## Phase 6E.6 — Reproductibilité sur clone indépendant (29 novembre 2026)

Validation locale à partir de `a321899` : clone neuf, environnement virtuel neuf, `uv sync --locked` réussi (134 paquets installés), Python 3.12.16, PyTorch 2.9.1+cu128, NumPy 2.2.6, pandas 2.3.3, Gymnasium 1.2.1, Gym Trading Env 0.3.5, Matplotlib 3.10.7, pytest 9.2.0 et Ruff 0.17.6. L'avertissement de hardlink de uv a entraîné une copie des fichiers, sans échec d'installation. Le fichier brut de confiance a été copié, les scripts de préparation/split/momentum ont été réexécutés ; égalité exacte des six DataFrames (8760×11, 744×11, 8016×11, 744×11, 8016×14, 744×14). Ruff conforme, 65 tests en 11,86 s. Le CSV de référence a été préservé dans le clone ; l'évaluation officielle du modèle figé a reproduit ses dix lignes et six colonnes (atol=1e-12, rtol=1e-9), +8,927 % vs +21,12 %, excès -12,193 points, 743 transitions par épisode. SHA256 des poids conforme. Aucun réentraînement, téléchargement neuf des données ni validation multiplateforme ; ne pas pousser depuis le clone de reproduction.

## E8 — Historique de l'implémentation initiale du PER

Branche `phase-8-prioritized-replay`, commit `4dc1bd7` : nouveau `src/agents/per.py`, `tests/test_per.py`, options de `src/train.py` réservées au DDQN exploratoire. Le chemin uniforme historique et le modèle de remise sont inchangés. PER proportionnel avec arbres somme/minimum, tirages indépendants avec remise, priorité brute |TD|+1e-6, insertion au maximum historique, mises à jour des indices répétés par maximum, pondération IS normalisée par le maximum global, beta linéaire de 0,4 à 1 sur les mises à jour planifiées. MSE pondérée et cible Double DQN inchangée. Alpha nul est uniforme **avec remise**, et non identique au ReplayBuffer historique sans remise. Sept cas de tests nouveaux prévus (72 tests attendus). À ce jalon historique, aucun test ni entraînement E8 n'avait encore été exécuté.

Protocole : E5d contrôle (lr=1e-4, largeur 128, gamma=0,99, epsilon min 0,10, décroissance 40000, pénalité nulle, 80000 interactions, CPU), variantes E8a/b/c alpha 0,3/0,6/1. Contrôle supplémentaire E8u alpha=0, pour distinguer l'effet de l'échantillonnage avec remise. Smoke tests V4, puis trois graines 42/43/44 par variante sur V4 et comparaison avec E5d historique ; extension aux fenêtres V1–V3 après validation des résultats. Beta évolue sur les mises à jour (19751 pour 80000 interactions). Aucune consultation du test officiel pour la sélection ; comparaisons rétrospectives exclusivement internes. Les résultats historiques et les poids/CSV de remise restent figés. Mesures de risque et coût des nouveaux agents à instrumenter avant comparaison finale.

## E8 — Résultats V4 validés et publiés (v2.11)

**Date :** 29 novembre 2026.
**Commit expérimental :** `921b2a5`.
**Branche :** `phase-8-prioritized-replay`.

### Validation technique

- 72 tests unitaires réussis, Ruff conforme.
- 4 smoke tests réussis.
- 12 entraînements complets de 80 000 interactions.
- 19 751 mises à jour par entraînement.
- 743 transitions de validation par agent.
- 57 fichiers publiés et contrôlés.
- 12 configurations distantes vérifiées.

### Résultats sur V4

| Configuration | Alpha | Moyenne (%) | Écart-type (pts) | Gain vs E5d (pts) | Changements moyens |
|---|---:|---:|---:|---:|---:|
| E5d | - | 2,0633 | 4,6140 | 0 | 53,67 |
| E8a | 0,3 | -0,6467 | 3,9127 | -2,7100 | 305,33 |
| E8c | 1,0 | -2,1733 | 3,2486 | -4,2367 | 174,67 |
| E8b | 0,6 | -2,7367 | 1,1951 | -4,8000 | 50,00 |
| E8u | 0 | -7,9567 | 9,7768 | -10,0200 | 152,67 |

### Conclusion scientifique

Aucune variante PER ne dépasse E5d en rendement
moyen sur V4. E8a est la meilleure variante PER.
E8b réduit la dispersion entre graines et légèrement
les changements de position, mais reste déficitaire.

Les variantes avec priorisation dépassent E8u en
moyenne, sans démontrer une supériorité sur E5d.

La dispersion entre graines ne mesure pas la
volatilité financière. Les changements de position
ne mesurent pas directement les commissions.

Les pertes MSE pondérées et non pondérées ne sont
pas directement comparables.

### Avancement cumulé

- 23 configurations expérimentales.
- 115 entraînements complets.
- 9 200 000 interactions hors smoke tests.
- 72 tests unitaires réussis.
- 25 graphiques.

### Résultats et visualisations

- [Comparaison](results/E8_comparison.csv)
- [Synthèse](results/E8_summary.csv)
- [Gains appariés](results/E8_gains_vs_E5d.csv)
- [Graphiques](figures/per/)

### Prochaine étape prévue à ce jalon historique

Réaliser 36 entraînements complémentaires sur
V1, V2 et V3 avec E8u, E8a, E8b et E8c,
graines 42, 43 et 44.

Comparer aux résultats historiques E5d, puis
instrumenter les risques et les coûts réels.

Le modèle officiel E5d et le CSV de remise restent
figés. Ces expériences sont exploratoires et ne
doivent pas utiliser la période officielle pour
sélectionner une nouvelle configuration.

## E8 — Bilan scientifique final (v2.12)

**Date :** 29 novembre 2026.

### Protocole et validation

- Double DQN, replay PER, alpha 0 / 0,3 / 0,6 / 1.
- Quatre fenêtres internes V1, V2, V3 et V4.
- Trois graines : 42, 43 et 44.
- 48 entraînements PER de 80 000 interactions.
- 12 entraînements historiques E5d comme référence.
- 60 modèles rechargés et validations reproduites.
- 43 860 transitions rapprochées comptablement.
- 72 tests unitaires réussis, Ruff conforme.
- Aucun réentraînement pendant les diagnostics.
- Poids et CSV protégés inchangés.

### Résultats financiers globaux

Moyennes sur 12 validations par configuration.

| Agent | Rendement exact (%) | Drawdown (%) | Volatilité horaire (%) | Commissions (USDT) | Turnover |
|---|---:|---:|---:|---:|---:|
| E5d | 0,2849 | 10,9383 | 0,3721 | 12,8361 | 141,7608 |
| E8u | -4,8601 | 15,0869 | 0,4410 | 24,5063 | 256,0410 |
| E8a | -5,5845 | 14,3342 | 0,4399 | 53,1559 | 559,3681 |
| E8b | -7,0127 | 13,3547 | 0,3737 | 29,4887 | 305,9323 |
| E8c | -6,1219 | 14,8406 | 0,4682 | 9,3832 | 100,2843 |

### Décomposition comptable du P&L

| Agent | Détention | Commissions | Intérêts nets | P&L net |
|---|---:|---:|---:|---:|
| E5d | 15,7225 | -12,8361 | -0,0375 | 2,8489 |
| E8u | -24,0798 | -24,5063 | -0,0151 | -48,6012 |
| E8a | -2,6867 | -53,1559 | -0,0021 | -55,8447 |
| E8b | -40,5822 | -29,4887 | -0,0564 | -70,1273 |
| E8c | -51,8249 | -9,3832 | -0,0107 | -61,2189 |

Montants moyens en USDT par validation.

### Conclusion scientifique

Aucune variante PER ne dépasse E5d en rendement
moyen sur aucune des quatre fenêtres internes.

E5d conserve les meilleurs rendement moyen,
drawdown moyen, volatilité horaire moyenne,
Sharpe et Sortino moyens.

E8a génère environ 4,14 fois les commissions
de E5d. E8c réduit les commissions de 26,9 %,
mais présente des pertes de détention importantes.

Toutes les variantes E8 présentent une exposition
cible moyenne positive, contrairement à E5d.

Les résultats ne démontrent pas une infériorité
universelle du PER. Ils sont limités au protocole,
aux données et aux graines étudiées.

La décomposition comptable n'est pas une
simulation contrefactuelle sans frais.

Décision : ne pas retenir le PER comme nouvelle
référence. Conserver E5d et le modèle officiel figé.

### Résultats reproductibles

- [Robustesse temporelle](results/per_robustness/)
- [Diagnostics financiers](results/per_diagnostics/)
- [Graphiques de robustesse](figures/per_robustness/)
- [Graphiques financiers](figures/per_diagnostics/)

### Avancement cumulé

- 23 configurations expérimentales.
- 151 entraînements complets.
- 12 080 000 interactions d'apprentissage.
- 72 tests unitaires réussis.
- 40 graphiques.
- E8 : expérimentation et diagnostics terminés.
- Prochaine expérience : E9, discount factor Gamma.

Le modèle officiel E5d et le CSV de remise restent
figés. Aucun choix de configuration complémentaire
ne repose sur la période officielle de test.

### Complément de synthèse E8 — v2.12.1

Les jalons antérieurs sont conservés à titre historique.
Le bilan E8 v2.12 et ce complément constituent
l'état expérimental actuel.

#### Rendements nets moyens par fenêtre (%)

Rendements issus des valorisations exactes des portefeuilles.

| Agent | V1 | V2 | V3 | V4 |
|---|---:|---:|---:|---:|
| E5d | 0,4614 | -3,9957 | 2,6064 | 2,0673 |
| E8u | -0,9979 | -8,9507 | -1,5350 | -7,9568 |
| E8a | -2,0279 | -14,5634 | -5,1003 | -0,6463 |
| E8b | -0,7039 | -17,3260 | -7,2829 | -2,7382 |
| E8c | -3,1530 | -13,1120 | -6,0504 | -2,1722 |

#### Performances ajustées du risque

| Agent | Sharpe horaire | Sortino horaire |
|---|---:|---:|
| E5d | 0,002348 | 0,004452 |
| E8u | -0,014368 | -0,018538 |
| E8a | -0,012793 | -0,016262 |
| E8b | -0,022952 | -0,028161 |
| E8c | -0,015282 | -0,021178 |

Ratios horaires non annualisés, taux sans risque nul.
Les moyennes sont calculées entre validations.

#### Distribution des actions (%)

| Agent | Short | Cash | Long 0,5 | Long 1 | Long 2 |
|---|---:|---:|---:|---:|---:|
| E5d | 49,13 | 7,46 | 21,63 | 9,96 | 11,82 |
| E8u | 22,44 | 7,64 | 7,91 | 40,65 | 21,36 |
| E8a | 17,61 | 16,35 | 23,50 | 10,98 | 31,57 |
| E8b | 26,32 | 22,96 | 18,33 | 19,48 | 12,91 |
| E8c | 24,69 | 11,83 | 21,20 | 12,73 | 29,54 |

Distribution calculée sur 8 772 décisions par configuration.
Les pourcentages sont arrondis.

#### Reproductibilité des analyses E8

Commandes de reproduction :

- `uv run python -m src.analyze_per`
- `uv run python -m src.analyze_per_robustness`
- `uv run python -m src.analyze_per_diagnostics`
- `uv run python -m src.plot_per_diagnostics`
- `uv run ruff check src tests`
- `uv run python -m pytest -q`

Les scripts refusent d'écraser les résultats existants.
Les exécuter dans un espace de reproduction distinct,
sans les fichiers de sortie déjà générés.

Les diagnostics nécessitent les 60 modèles expérimentaux
sauvegardés localement dans models/ et les données préparées.
Les poids intermédiaires ne sont pas versionnés.
La reproduction des diagnostics sur clone neuf nécessite
donc leur transfert ou leur réentraînement.

#### État scientifique actuel

- E8 entièrement exécutée et publiée au commit dbec037.
- 23 configurations expérimentales.
- 151 entraînements complets hors smoke tests.
- 12 080 000 interactions d'apprentissage.
- 72 tests réussis et Ruff conforme.
- 40 graphiques versionnés.
- 43 860 transitions financières rapprochées.
- E5d reste la référence expérimentale.
- Modèle officiel, configuration et CSV inchangés.
- Prochain jalon : E9, étude du facteur Gamma.
- E9 à E13 et phase 9 restent exploratoires.
- Soutenance et remise restent à préparer.

Les quatre fenêtres internes ne constituent pas quatre
tests indépendants. Les conclusions restent descriptives
et limitées aux données et graines étudiées.

## E9 — Résultats intermédiaires V4 (v2.12.2)

**Date :** 29 novembre 2026.

### Implémentation

- Argument --gamma ajouté dans src/train.py.
- Valeur historique par défaut : 0,99.
- Protection du mode d'entraînement final.
- 15 nouveaux tests, soit 87 tests réussis.
- Quatre smoke tests validés.
- Implémentation publiée au commit 37fa58b.
- Replay uniforme historique sans remise.
- Seul Gamma varie entre les configurations comparables.

### Protocole V4

- Quatre nouvelles configurations : E9a, E9b, E9c, E9d.
- Trois graines : 42, 43 et 44.
- 12 nouveaux entraînements de 80 000 interactions.
- Trois entraînements historiques E5d comme contrôle.
- 19 751 mises à jour par entraînement.
- 743 transitions par validation.
- Architecture 7-128-128-5, CPU.
- 15 modèles contrôlés.

### Résultats V4

Rendements en pourcentage et écarts-types en points.

| Agent | Gamma | Seed 42 | Seed 43 | Seed 44 | Moyenne | Ecart-type |
|---|---:|---:|---:|---:|---:|---:|
| E5d | 0,99 | 4,38 | -3,25 | 5,06 | 2,0633 | 4,6140 |
| E9a | 0,90 | -2,57 | -2,01 | -12,50 | -5,6933 | 5,9014 |
| E9b | 0,95 | 1,63 | 1,53 | -1,62 | 0,5133 | 1,8482 |
| E9c | 0,98 | -14,29 | -5,90 | -1,57 | -7,2533 | 6,4671 |
| E9d | 0,995 | -6,78 | 1,53 | 4,05 | -0,4000 | 5,6671 |

| Agent | Gain moyen vs E5d (points) | Changements moyens | Fréquence (%) |
|---|---:|---:|---:|
| E5d | 0 | 53,67 | 7,2230 |
| E9a | -7,7567 | 167,00 | 22,4764 |
| E9b | -1,5500 | 53,00 | 7,1332 |
| E9c | -9,3167 | 285,33 | 38,4029 |
| E9d | -2,4633 | 17,67 | 2,3777 |

### Conclusion intermédiaire

E5d conserve le meilleur rendement moyen sur V4.

E9b présente la plus faible dispersion entre graines.
E9d présente la plus faible fréquence de changement
de position.

Aucune variante E9 ne dépasse E5d en moyenne sur V4.

La dispersion entre graines ne constitue pas une
mesure directe du risque financier. Les barres
d'erreur représentent un écart-type et non un
intervalle de confiance.

Les quatre variantes seront conservées pour les
36 entraînements complémentaires sur V1, V2 et V3.

Aucun choix définitif de Gamma à ce stade.

### Reproductibilité

- Script : src/analyze_gamma.py
- Commande : `uv run python -m src.analyze_gamma --scope v4`
- [CSV de synthèse](results/gamma_v4/)
- [Graphiques V4](figures/gamma_v4/)

Utiliser un espace distinct sans les dossiers de
sortie existants pour reproduire les analyses.

### Etat actuel du projet

- 27 configurations expérimentales.
- 163 entraînements complets hors smoke tests.
- 13 040 000 interactions d'apprentissage.
- 87 tests réussis.
- 44 graphiques.
- E8 terminée et intégrée dans main.
- E9 : implémentation, tests et V4 terminés.
- Prochain jalon : robustesse temporelle E9 sur V1-V3.
- Modèle officiel, configuration et CSV de remise figés.
- Les bilans antérieurs sont conservés comme historique.

## E9 - Bilan complet du discount factor (v2.13)

**Date :** 29 novembre 2026.

### Statut et protocole

E9 est terminée expérimentalement. Les bilans précédents
sont conservés à titre historique.

- Double DQN, replay uniforme sans remise.
- E5d : Gamma 0,99 (contrôle historique).
- E9a : Gamma 0,90.
- E9b : Gamma 0,95.
- E9c : Gamma 0,98.
- E9d : Gamma 0,995.
- Architecture 7-128-128-5, CPU.
- 18 181 paramètres par réseau.
- Graines 42, 43 et 44.
- Quatre fenêtres internes V1 à V4.
- 80 000 interactions par entraînement.
- 19 751 mises à jour par entraînement E9.
- 48 nouveaux entraînements et 12 contrôles E5d.
- 60 modèles comparés.
- 43 860 transitions financières analysées.
- Aucun accès au test officiel pour la sélection.

### Robustesse temporelle

Rendements issus de l'évaluateur historique arrondi.

| Agent | Gamma | Moyenne (%) | Ecart-type (pts) | Minimum (%) | Maximum (%) | Gain vs E5d (pts) | Marché battu | E5d battu |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E5d | 0,990 | 0,2842 | 9,7478 | -23,0000 | 17,8800 | 0,0000 | 7/12 | 0/12 |
| E9a | 0,900 | -3,4150 | 12,2763 | -35,8400 | 15,7300 | -3,6992 | 3/12 | 4/12 |
| E9b | 0,950 | -2,4200 | 4,9072 | -8,6800 | 8,7400 | -2,7042 | 7/12 | 4/12 |
| E9c | 0,980 | -4,3358 | 11,3279 | -32,7000 | 6,3400 | -4,6200 | 7/12 | 3/12 |
| E9d | 0,995 | 1,5808 | 8,3987 | -11,6800 | 20,2400 | 1,2967 | 10/12 | 6/12 |

### Rendements nets exacts par fenêtre (%)

| Agent | V1 | V2 | V3 | V4 |
| --- | --- | --- | --- | --- |
| E5d | 0,4614 | -3,9957 | 2,6064 | 2,0673 |
| E9a | 1,7465 | -6,0749 | -3,6320 | -5,6939 |
| E9b | -0,8719 | -4,7391 | -4,5778 | 0,5146 |
| E9c | 4,2422 | -16,0305 | 1,6927 | -7,2551 |
| E9d | 5,7860 | 0,2254 | 0,7109 | -0,3963 |

### Rendements nets et risques financiers

| Agent | Rendement (%) | Drawdown (%) | Volatilité horaire (%) | Sharpe | Sortino |
| --- | --- | --- | --- | --- | --- |
| E5d | 0,2849 | 10,9383 | 0,3721 | 0,002348 | 0,004452 |
| E9a | -3,4136 | 12,9274 | 0,4663 | -0,005097 | -0,005199 |
| E9b | -2,4186 | 10,7454 | 0,4033 | -0,010431 | -0,014449 |
| E9c | -4,3377 | 12,5065 | 0,3966 | -0,010811 | -0,012412 |
| E9d | 1,5815 | 9,3410 | 0,3804 | -0,000970 | 0,000504 |

Ratios horaires non annualisés, taux sans risque nul.
Les indicateurs sont moyennés entre validations.

### Décomposition du P&L

Montants moyens en USDT, capital initial de 1 000 USDT.
P&L net = Holding P&L - commissions + intérêts nets.

| Agent | Holding P&L | Commissions | Intérêts nets | P&L net |
| --- | --- | --- | --- | --- |
| E5d | 15,7225 | 12,8361 | -0,0375 | 2,8489 |
| E9a | -4,7579 | 29,3676 | -0,0104 | -34,1358 |
| E9b | -13,6993 | 10,4587 | -0,0276 | -24,1856 |
| E9c | -25,4711 | 17,8914 | -0,0144 | -43,3769 |
| E9d | 36,5518 | 20,6753 | -0,0617 | 15,8148 |

### Activité de trading et exposition

| Agent | Turnover | Changements (%) | Position cible signée (%) | Position réelle absolue (%) |
| --- | --- | --- | --- | --- |
| E5d | 141,7608 | 12,1602 | -5,0481 | 93,3721 |
| E9a | 334,8204 | 17,8699 | 59,4787 | 116,8460 |
| E9b | 105,8452 | 11,0628 | 55,7734 | 95,8202 |
| E9c | 184,3271 | 13,8868 | 80,3084 | 92,9328 |
| E9d | 199,5329 | 17,1478 | 27,3306 | 100,5699 |

### Distribution exacte des actions (%)

| Agent | Short | Cash | Long 0,5 | Long 1 | Long 2 |
| --- | --- | --- | --- | --- | --- |
| E5d | 49,13 | 7,46 | 21,63 | 9,96 | 11,82 |
| E9a | 30,04 | 8,20 | 9,13 | 20,58 | 32,06 |
| E9b | 20,10 | 15,55 | 22,85 | 19,06 | 22,45 |
| E9c | 6,58 | 24,26 | 12,88 | 32,02 | 24,26 |
| E9d | 37,57 | 8,96 | 18,49 | 15,01 | 19,96 |

### Conclusion scientifique

E9d (Gamma = 0,995) constitue le meilleur candidat
exploratoire de E9 en rendement net moyen.

- Rendement E9d : +1,581481 %.
- Rendement E5d : +0,284889 %.
- Gain exact : +1,296592 point.
- Drawdown moyen E9d : 9,3410 %.
- Drawdown moyen E5d : 10,9383 %.
- Commissions E9d : 20,6753 USDT.
- Commissions E5d : 12,8361 USDT.
- E9d bat le marché dans 10 validations sur 12.
- E9d bat E5d dans 6 comparaisons appariées sur 12.

E9d domine sur V1 et V2 ; E5d domine sur V3 et V4,
parmi les cinq configurations apprenantes étudiées.

E9d améliore le rendement net moyen et le drawdown,
mais augmente les commissions, le turnover et la
fréquence des changements de position.

E5d conserve une volatilité horaire inférieure
et de meilleurs ratios moyens de Sharpe et Sortino.

E9b minimise les commissions, le turnover et la
dispersion des rendements, mais reste non rentable
en moyenne.

Les résultats sont descriptifs. Les fenêtres internes
réutilisées ne constituent pas des tests indépendants.
Aucune supériorité statistique ni généralisation
future ne sont démontrées.

La décomposition des coûts est comptable et ne
constitue pas une simulation contrefactuelle sans frais.

E9d reste un candidat exploratoire.
E5d demeure la référence et le modèle officiel figé.
Aucune nouvelle sélection sur le test officiel.

### Reproductibilité

Commandes à exécuter dans un espace distinct,
avec les poids expérimentaux disponibles et sans
dossiers de sortie préexistants :

    uv run python -m src.analyze_gamma --scope v4
    uv run python -m src.analyze_gamma --scope all
    uv run python -m src.analyze_gamma_diagnostics
    uv run python -m src.plot_gamma_diagnostics
    uv run ruff check src tests
    uv run python -m pytest -q

Résultats disponibles :

- [Synthèse V4](results/gamma_v4/)
- [Robustesse](results/gamma_robustness/)
- [Diagnostics financiers](results/gamma_diagnostics/)
- [Graphiques V4](figures/gamma_v4/)
- [Graphiques de robustesse](figures/gamma_robustness/)
- [Graphiques financiers](figures/gamma_diagnostics/)

### Validation technique

- 60 modèles contrôlés.
- 43 860 transitions réconciliées.
- 10 graphiques financiers.
- Ruff conforme.
- 87 tests réussis.
- Poids, configuration et CSV officiels inchangés.

### État du projet a la cloture de E9

- 27 configurations expérimentales.
- 199 entraînements complets hors smoke tests.
- 15 920 000 interactions d'apprentissage.
- 59 graphiques.
- 87 tests réussis.
- E8 et E9 terminées expérimentalement.
- E9d : candidat exploratoire uniquement.
- E5d : modèle officiel inchangé.
- Prochain jalon : E10, espace des actions.

E10 est repartie de Gamma 0,99 afin d'isoler l'effet
de l'espace des actions. Une combinaison avec
Gamma 0,995 pourra être étudiée séparément.

## E10 - Bilan complet de l'espace des actions (v2.14)

### Protocole

E10 est terminee experimentalement. Les bilans
precedents sont conserves a titre historique.

- Double DQN, Gamma 0.99.
- Replay uniforme sans remise.
- Architecture 7-128-128-N, CPU.
- Graines 42, 43 et 44.
- Quatre fenetres internes V1 a V4.
- 80 000 interactions par entrainement.
- 19 751 mises a jour par entrainement.
- 48 nouveaux entrainements complets E10.
- 12 controles historiques E5d reutilises.
- 60 modeles compares et rejoues.
- 43 860 transitions financieres reconciliees.
- Aucun usage du test officiel pour la selection.

### Espaces des actions

| Agent | Positions | Actions | Parametres |
| --- | --- | ---: | ---: |
| E5d | [-1, 0, 0.5, 1, 2] | 5 | 18181 |
| E10a | [-1, 0, 1] | 3 | 17923 |
| E10b | [0, 0.5, 1] | 3 | 17923 |
| E10c | [-1, -0.5, 0, 0.5, 1] | 5 | 18181 |
| E10d | [-1, -0.5, 0, 0.25, 0.5, 0.75, 1] | 7 | 18439 |

Random utilise les actions disponibles pour chaque
configuration. Cash, Short et BuyAndHold restent
des references historiques communes.

### Robustesse temporelle

Rendements historiques arrondis par l'environnement.

| Agent | Moyenne (%) | Ecart-type (pts) | Minimum (%) | Maximum (%) | Gain vs E5d (pts) |
| --- | ---: | ---: | ---: | ---: | ---: |
| E5d | 0.2842 | 9.7478 | -23.00 | 17.88 | 0.0000 |
| E10a | -4.5875 | 7.2438 | -15.75 | 6.93 | -4.8717 |
| E10b | -2.7725 | 4.1027 | -8.10 | 2.51 | -3.0567 |
| E10c | -2.1008 | 5.6474 | -15.63 | 5.33 | -2.3850 |
| E10d | 1.3092 | 3.7116 | -6.48 | 9.74 | 1.0250 |

### Rendements nets exacts par fenetre (%)

| Agent | V1 | V2 | V3 | V4 |
| --- | ---: | ---: | ---: | ---: |
| E5d | 0.4614 | -3.9957 | 2.6064 | 2.0673 |
| E10a | -4.5109 | -10.5008 | 1.9392 | -5.2739 |
| E10b | 0.5371 | -4.1099 | -4.7258 | -2.7903 |
| E10c | -0.2134 | -6.7874 | 0.6074 | -2.0052 |
| E10d | 2.0673 | 2.0792 | 0.7062 | 0.3883 |

### Rendement et risque financiers

| Agent | Rendement (%) | Drawdown (%) | Volatilite horaire (%) | Sharpe | Sortino |
| --- | ---: | ---: | ---: | ---: | ---: |
| E5d | 0.2849 | 10.9383 | 0.3721 | 0.002348 | 0.004452 |
| E10a | -4.5866 | 11.9302 | 0.3284 | -0.020579 | -0.026951 |
| E10b | -2.7722 | 7.4688 | 0.2581 | -0.010494 | -0.013689 |
| E10c | -2.0996 | 7.7111 | 0.2369 | -0.012441 | -0.016020 |
| E10d | 1.3103 | 6.3146 | 0.2400 | 0.005783 | 0.009504 |

Ratios horaires non annualises, taux sans risque nul.
E10a V2 seed42 reste en Cash. Ses ratios sont
indefinis et conserves en NaN.
Moyennes Sharpe/Sortino : 11 observations pour E10a,
12 pour les autres agents.

### Decomposition du P&L

Moyennes en USDT, capital initial de 1 000 USDT.

| Agent | Holding P&L | Commissions | Interets nets | P&L net |
| --- | ---: | ---: | ---: | ---: |
| E5d | 15.7225 | 12.8361 | -0.0375 | 2.8489 |
| E10a | -25.0931 | 20.6204 | -0.1525 | -45.8661 |
| E10b | -16.1114 | 11.6108 | 0.0000 | -27.7222 |
| E10c | -10.2856 | 10.7038 | -0.0069 | -20.9963 |
| E10d | 19.5530 | 6.4488 | -0.0014 | 13.1028 |

P&L net = Holding P&L - commissions + interets nets.
La decomposition est comptable, non contrefactuelle.

### Activite et exposition

| Agent | Turnover | Changements (%) | Cible signee (%) | Cible absolue (%) | Exposition reelle absolue (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| E5d | 141.7608 | 12.1602 | -5.0481 | 93.3819 | 93.3721 |
| E10a | 214.8175 | 24.1517 | -16.8322 | 78.5581 | 79.7033 |
| E10b | 118.5807 | 25.0164 | 55.3083 | 55.3083 | 55.2346 |
| E10c | 109.1307 | 17.3858 | 18.1012 | 56.6801 | 56.2780 |
| E10d | 62.9266 | 15.0572 | 18.1695 | 62.5168 | 61.7009 |

E10d utilise les sept positions disponibles.
Les positions longues 0.25, 0.5 et 0.75
representent 59.48 % de ses 8 772 decisions.

### Conclusions et limites

E10d est la meilleure configuration de E10.
Elle depasse E5d de 1.025 point en moyenne historique
et de 1.0254 point selon les valorisations exactes.

Elle reduit les commissions d'environ 49.76 %,
le drawdown moyen de 42.27 % et le turnover de 55.61 %.
Les changements plus frequents ne se traduisent
donc pas necessairement par des couts superieurs.

E10d obtient huit validations positives sur douze,
bat le marche neuf fois et E5d six fois.
Elle presente une moyenne positive sur les quatre
fenetres, mais ne bat pas E5d sur chacune.

E9d conserve un rendement moyen superieur (1.5815 %).
E10d presente un meilleur compromis empirique
rendement-risque-couts.

La granularite, les limites de position et la taille
de la couche de sortie changent simultanement.
La superiorite statistique n'est pas demontree.

E9d et E10d restent des candidats exploratoires.
Une combinaison ulterieure pourra etre testee
separement sur les validations internes.
E5d officiel reste fige.

### Reproduction des analyses

    uv run python -m src.analyze_action_space --scope v4
    uv run python -m src.analyze_action_space --scope all
    uv run python -m src.analyze_action_space_diagnostics
    uv run python -m src.plot_action_space_diagnostics

Les scripts refusent d'ecraser les sorties existantes.

- [Resultats V4](results/action_space_v4/)
- [Robustesse](results/action_space_robustness/)
- [Diagnostics financiers](results/action_space_diagnostics/)
- [Graphiques V4](figures/action_space_v4/)
- [Graphiques de robustesse](figures/action_space_robustness/)
- [Graphiques financiers](figures/action_space_diagnostics/)

### Validation technique

- Quatre smoke tests E10.
- 48 entrainements complets E10.
- 60 modeles controles.
- 43 860 transitions financieres reconciliees.
- 18 CSV de synthese et diagnostic E10.
- 23 graphiques E10.
- Ruff conforme.
- 122 tests reussis.
- Poids, configuration et CSV officiels inchanges.

### Etat actuel du projet

- 31 configurations experimentales.
- 247 entrainements complets hors smoke tests.
- 19 760 000 interactions d'apprentissage.
- 82 graphiques.
- 122 tests reussis.
- E8, E9 et E10 terminees experimentalement.
- E5d officiel inchange.
- Prochain jalon : E11, replay, batch, cible et frequence.

E11 repartira du controle historique E5d pour
isoler les effets des nouveaux hyperparametres.

## E11 - Validation V4 (29 novembre 2026)

### Protocole experimental

- Controle historique : E5d.
- Algorithme : DDQN, replay uniforme.
- Gamma : 0.99.
- Positions : -1, 0, 0.5, 1, 2.
- Graines : 42, 43, 44.
- Budget : 80 000 interactions par entrainement.
- CPU et autres hyperparametres E5d conserves.
- Un seul hyperparametre explicite modifie par variante.
- Validation V4 : 17 juillet au 17 aout 2026.
- Aucun nouvel usage du test officiel.

### Resultats V4

| Agent | Parametre modifie | Rendement moyen | Ecart-type | Gain vs E5d |
|---|---|---:|---:|---:|
| E5d | Controle | +2.0633 % | 4.6140 | 0.0000 |
| E11a | Buffer 10000 | -9.5367 % | 13.2188 | -11.6000 |
| E11b | Buffer 25000 | -8.0633 % | 10.2799 | -10.1267 |
| E11c | Buffer 100000 | -1.1933 % | 9.7985 | -3.2567 |
| E11d | Batch 32 | -1.8333 % | 5.8651 | -3.8967 |
| E11e | Batch 128 | -2.3600 % | 3.7487 | -4.4233 |
| E11f | Batch 256 | -3.9100 % | 1.9322 | -5.9733 |
| E11g | Target 100 | -10.1933 % | 9.4173 | -12.2567 |
| E11h | Target 500 | -3.1000 % | 2.2350 | -5.1633 |
| E11i | Target 1000 | -6.1267 % | 3.7570 | -8.1900 |
| E11j | Train freq 1 | -0.2400 % | 3.2116 | -2.3033 |
| E11k | Train freq 8 | -3.2633 % | 6.4654 | -5.3267 |

Rendement du marche : -1.54 %.
Les rendements sont issus des CSV historiques arrondis.
Les gains et ecarts-types sont exprimes en points.

### Budget d'optimisation

- E5d et E11a-i : 19 751 mises a jour par modele.
- E11j : 79 001 mises a jour.
- E11k : 9 876 mises a jour.
- E11f : 5 056 256 transitions echantillonnees.
- E11j : 5 056 064 transitions echantillonnees.
- Les transitions echantillonnees peuvent etre reutilisees.
- Le budget d'interactions est constant, pas le cout de calcul.

### Analyse comportementale

- E11g : 66.49 % de changements d'action.
- E11f : 1.26 % de changements d'action.
- E11f : 141.90 % d'exposition cible absolue.
- E11j : 41.14 % de changements d'action.
- E5d : 7.22 % de changements d'action.
- Les commissions et le risque seront mesures par rejeu.

### Conclusions provisoires

E5d reste le meilleur controle sur V4.
Les onze variantes E11 ont un gain moyen negatif.
E11j est la meilleure nouvelle variante sur cette fenetre.
E11c obtient le meilleur rendement individuel : +10.12 %,
mais presente une dispersion importante.

Aucune superiorite statistique n'est demontree.
Conserver toutes les variantes pour V1, V2 et V3.
Les fenetres restent des validations internes reutilisees.
E5d officiel, ses poids et son CSV restent figes.

### Reproduction

    uv run python -m src.analyze_training_hyperparameters --scope v4

- [Resultats V4](results/training_hyperparameters_v4/)
- [Graphiques V4](figures/training_hyperparameters_v4/)

### Validation et avancement

- 11 smoke tests E11 valides.
- 33 entrainements complets E11 V4.
- 36 modeles analyses avec E5d.
- 2 640 000 nouvelles interactions.
- 799 908 nouvelles mises a jour.
- 7 CSV et 8 PNG E11 V4.
- Ruff conforme et 172 tests reussis.
- Artefacts officiels inchanges.

Etat du projet au jalon E11 V4 :

- 42 configurations experimentales.
- 280 entrainements complets hors smoke tests.
- 22 400 000 interactions d'apprentissage.
- 90 graphiques generes.
- 172 tests reussis.

Prochain jalon : 99 entrainements complementaires
sur V1, V2 et V3, puis analyse des 144 modeles
et diagnostics financiers E11.

## E11 - Bilan complet des hyperparametres (v2.15)

### Protocole

- Controle historique E5d, DDQN avec replay uniforme.
- Quatre fenetres internes V1-V4 et trois graines.
- 80 000 interactions par entrainement, CPU.
- Gamma 0.99 et espace d'actions historique.
- Un seul hyperparametre explicite modifie par variante.
- 132 nouveaux entrainements complets E11.
- 144 modeles analyses, dont 12 controles E5d.
- Aucun nouvel usage du test officiel.

### Resultats financiers exacts

Moyennes sur 12 validations par configuration.
Capital initial : 1000 USDT.
Sharpe et Sortino horaires, non annualises, taux sans risque nul.

| Agent | Net return (%) | MDD (%) | Volatility (%) | Fees (USDT) | Turnover | Sharpe | Sortino |
|---|---:|---:|---:|---:|---:|---:|---:|
| E5d | +0.2849 | 10.9383 | 0.3721 | 12.8361 | 141.7608 | 0.002348 | 0.004452 |
| E11i | -0.1319 | 10.4012 | 0.3559 | 4.3952 | 43.7481 | -0.001840 | -0.000389 |
| E11h | -0.7919 | 9.7296 | 0.3683 | 18.2315 | 191.9265 | 0.001134 | 0.012429 |
| E11d | -2.7676 | 11.9594 | 0.4379 | 48.4662 | 502.2567 | -0.006615 | -0.007779 |
| E11f | -2.9907 | 13.6113 | 0.4773 | 8.1334 | 84.1902 | -0.006495 | -0.006954 |
| E11b | -3.5847 | 12.6075 | 0.3983 | 26.0046 | 272.5750 | -0.011616 | -0.015612 |
| E11c | -4.2263 | 12.3529 | 0.3738 | 12.4323 | 122.8727 | -0.013673 | -0.015432 |
| E11k | -5.4616 | 13.4911 | 0.4397 | 13.9104 | 146.7877 | -0.014147 | -0.018112 |
| E11e | -5.8858 | 14.9618 | 0.5050 | 16.4644 | 167.7900 | -0.014622 | -0.019835 |
| E11j | -6.3713 | 14.8215 | 0.4397 | 33.9444 | 361.9006 | -0.011495 | -0.011880 |
| E11a | -7.4512 | 14.3904 | 0.4495 | 32.1984 | 354.6596 | -0.019380 | -0.026223 |
| E11g | -8.7605 | 16.7263 | 0.4170 | 52.8180 | 572.1772 | -0.026261 | -0.035279 |

### Conclusions scientifiques

E5d conserve le meilleur rendement moyen de E11.
Les valeurs historiques restent preferees pour le
rendement parmi les configurations testees :

- Replay buffer : 50 000.
- Batch size : 64.
- Target update frequency : 250.
- Training frequency : 4.

E11i (cible 1000) est la meilleure nouvelle variante
en rendement moyen, mais ne depasse pas E5d.
Elle reduit les commissions de 65.76 % environ
et le turnover de 69.14 % environ.

E11i gagne 6 validations sur 12 en rendement positif,
bat le marche 5 fois et E5d 5 fois.
Elle reste un candidat exploratoire secondaire.

E11h (cible 500) obtient le plus faible drawdown moyen
de E11 et le meilleur Sortino moyen de E11.

E11d (batch 32) obtient un holding P&L moyen
de +20.8024 USDT, mais paie 48.4662 USDT de commissions.
La decomposition comptable ne constitue pas
une simulation contrefactuelle sans frais.

E11g (cible 100) obtient le pire rendement moyen,
les commissions et le drawdown moyens les plus eleves.

E11j effectue 79 001 mises a jour par entrainement,
contre 19 751 pour E5d.
Sa loss finale moyenne est la plus faible,
mais son rendement net est de -6.3713 % environ.
La loss ne constitue pas une mesure directe
de la qualite financiere de la politique.

### Limites experimentales

- Les fenetres sont des validations internes reutilisees.
- Les trois graines ne constituent pas trois marches independants.
- Aucune superiorite statistique n'est demontree.
- Le budget d'interactions est constant, pas le budget de calcul.
- Modifier train_freq change aussi le nombre de mises a jour
  et de synchronisations du reseau cible.
- Le buffer de 100 000 ne contient que 80 000 transitions au maximum.
- Les transitions echantillonnees incluent leur reutilisation.
- E11g V4 seed42, E11h V2 seed44 et E11k V4 seed42
  restent integralement en cash.
- Les ratios de risque indefinis sont conserves manquants.
  Pour E11g, E11h et E11k, leurs moyennes reposent sur 11 runs.

### Comparaison avec E9 et E10

E9d : rendement net moyen +1.5815 %.
E10d : rendement net moyen +1.3103 %, drawdown 6.3146 %,
commissions 6.4488 USDT.
E11i : commissions 4.3952 USDT, rendement -0.1319 %.

E9d et E10d restent les candidats exploratoires prioritaires.
E11i est un candidat secondaire pour une combinaison
ulterieure separee, eventuellement E14.

E5d officiel reste fige et ses six artefacts sont inchanges.
Aucune nouvelle selection sur le test officiel.

### Reproduction

    uv run python -m src.analyze_training_hyperparameters --scope v4
    uv run python -m src.analyze_training_hyperparameters --scope all
    uv run python -m src.analyze_training_hyperparameters_diagnostics
    uv run python -m src.plot_training_hyperparameters_diagnostics

Les scripts refusent d'ecraser les sorties existantes.
Le rejeu financier requiert les poids experimentaux locaux.

- [Resultats V4](results/training_hyperparameters_v4/)
- [Robustesse](results/training_hyperparameters_robustness/)
- [Diagnostics financiers](results/training_hyperparameters_diagnostics/)
- [Graphiques V4](figures/training_hyperparameters_v4/)
- [Graphiques robustesse](figures/training_hyperparameters_robustness/)
- [Graphiques financiers](figures/training_hyperparameters_diagnostics/)

### Validation technique

- 11 smoke tests E11, exclus du bilan des entrainements.
- 132 nouveaux entrainements complets.
- 10 560 000 nouvelles interactions.
- 3 199 632 nouvelles mises a jour de l'optimiseur.
- 99 entrainements V1-V3 : 35 min 50 s.
- 144 modeles rejoues en 30.58 s.
- 105 264 transitions financieres reconciliees.
- Erreur maximale de reconciliation : 0.0.
- 18 CSV de synthese et diagnostic E11.
- 27 graphiques E11.
- Ruff conforme et 172 tests reussis.

### Etat du projet

- 42 configurations experimentales.
- 379 entrainements complets, dont 378 experimentaux et 1 final.
- 30 320 000 interactions hors smoke tests.
- 109 graphiques.
- 172 tests reussis.
- E8 a E11 terminees experimentalement.

### Prochain jalon

E12 : feature engineering causal, controle E5d
et comparaison avec le momentum E2.

Verifier les indicateurs, la causalite, le warm-up,
les dimensions des observations et l'absence de fuite temporelle.
Conserver la separation officielle et le protocole V1-V4.

## E12 - Validation V4 (30 novembre 2026)

### Protocole

- DDQN, hyperparametres historiques E5d.
- Gamma 0.99, replay uniforme, cinq actions.
- 80 000 interactions par modele, CPU.
- Neuf nouveaux ensembles de features causales.
- E12m : momentum historique reentraine avec E5d.
- Neuf jeux de donnees de 8760 lignes.
- 168 heures de prechauffage.
- Graines 42, 43 et 44.
- Aucun usage supplementaire du test officiel.

### Validation technique

- 53 nouveaux tests et 225 tests globaux.
- 9 smoke tests reussis, exclus des compteurs.
- 27 nouveaux entrainements V4.
- 2 160 000 nouvelles interactions.
- 533 277 mises a jour de l'optimiseur.
- 30 modeles compares, 22 290 decisions.
- 7 CSV et 7 graphiques.
- Artefacts officiels inchanges.

### Resultats V4

| Agent | Features | State dim | Parameters | Mean return (%) | SD | Gain vs E5d (pp) | Action changes (%) |
|---|---|---:|---:|---:|---:|---:|---:|
| E5d | base | 7 | 18181 | +2.0633 | 4.6140 | +0.0000 | 7.2230 |
| E12a | e12_returns | 10 | 18565 | +0.7967 | 2.4150 | -1.2667 | 1.1216 |
| E12f | e12_volume | 10 | 18565 | -0.2633 | 8.5314 | -2.3267 | 40.8255 |
| E12g | e12_candles | 11 | 18693 | -0.5933 | 2.1602 | -2.6567 | 0.4486 |
| E12c | e12_rsi | 9 | 18437 | -3.4133 | 4.3279 | -5.4767 | 15.9713 |
| E12h | e12_combined | 30 | 21125 | -5.1900 | 6.1933 | -7.2533 | 51.8618 |
| E12d | e12_volatility | 11 | 18693 | -6.2767 | 7.2580 | -8.3400 | 35.8008 |
| E12e | e12_macd | 10 | 18565 | -8.8433 | 8.2143 | -10.9067 | 31.7183 |
| E12m | e12_momentum | 10 | 18565 | -13.5400 | 10.5085 | -15.6033 | 49.9776 |
| E12b | e12_trend | 11 | 18693 | -16.0500 | 14.6858 | -18.1133 | 65.7694 |

### Conclusions provisoires

E5d conserve le meilleur rendement moyen.
E12a est la meilleure nouvelle variante.
E12g presente le plus faible ecart-type entre graines.
E12a et E12g ont des politiques presque statiques.
E12b presente une frequence elevee de changements.
Les couts financiers seront examines separement.

E12h comporte 21 125 parametres contre 18 181
pour E5d. L'enrichissement des observations modifie
aussi la capacite du reseau.

Aucune variante n'est eliminee sur la seule fenetre V4.
Aucune superiorite statistique n'est demontree.

### Reproduction

    uv run python -m src.prepare_features
    uv run python -m src.analyze_feature_engineering --scope v4

- [Resultats V4](results/feature_engineering_v4/)
- [Graphiques V4](figures/feature_engineering_v4/)

### Etat du projet

- 51 configurations experimentales.
- 406 entrainements complets.
- 32 480 000 interactions hors smoke tests.
- 225 tests reussis.
- 116 graphiques.
- Prochain jalon : 81 entrainements V1-V3.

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

- [Robustesse](results/feature_engineering_robustness/)
- [Graphiques de robustesse](figures/feature_engineering_robustness/)
- [Diagnostics financiers](results/feature_engineering_diagnostics/)
- [Graphiques financiers](figures/feature_engineering_diagnostics/)

### Etat consolide du projet

- 51 configurations experimentales.
- 487 entrainements complets : 486 experimentaux et 1 final.
- 38 960 000 interactions hors smoke tests.
- 225 tests reussis.
- 134 graphiques generes.
- E12 terminee experimentalement.
- Prochain jalon : audit d'integration, puis E13.

### E13 - Prochaines investigations

Etudier les budgets d'apprentissage, les conditions
initiales, les periodes d'entrainement, les checkpoints
et la distinction terminaison/troncature.

Auditer d'abord les donnees disponibles et le code.
Conserver le protocole chronologique, le controle E5d
et la protection du modele officiel.

---

## Complement de synthese E13 - v2.20

Date : 2026-12-01.
Commit scientifique : 854f316.

### Etat cumule du projet

| Indicateur | Valeur |
|---|---:|
| Configurations et protocoles | 61 |
| Entrainements complets | 607 |
| Entrainements exploratoires | 606 |
| Entrainements officiels | 1 |
| Interactions cumulees | 51 920 000 |
| Graphiques | 186 |
| Tests valides | 321 |

### Resultats E13i et E13j

- E13i Best : rendement moyen de -9.198331 %.
- E13i Last : rendement moyen de -6.163329 %.
- Reproductibilite historique E13i : 9/9 poids finaux identiques.
- E13j : historique glissant de six mois.
- E13j : 12 entrainements de 80 000 interactions.
- E13j : rendement moyen de +3.644514 %.
- Gain moyen apparie face a E5d : +3.359625 points.
- Gain median apparie : +3.9789 points.
- Comparaisons gagnantes : 7/12.
- Fenetres ameliorees : 3/4.
- Drawdown moyen : 9.03 %.
- Commissions moyennes : 19.41 USDT.
- Turnover cumule moyen : 181.66.
- Rendement median : +0.1613 %.
- Ecart-type des rendements : 15.2626 %.

### Integrite et validation

- 36/36 empreintes SHA-256 verifiees.
- 26 316 transitions financieres analysees.
- 321 tests valides.
- Ruff, formatage et compilation valides.
- Notebooks exclus des controles Ruff.
- Artefacts officiels inchanges par rapport au commit 10ce550.
- Rendement officiel E5d : +8.927 %.

Les performances exploratoires ne constituent pas des
performances sur le jeu officiel d'evaluation.
### Analyse complementaire E13

Dans le protocole E13i teste, la selection du meilleur
checkpoint intermediaire ne generalise pas mieux
que la politique Last en moyenne.

E13j ameliore le rendement moyen mais augmente
la dispersion par rapport a E5d.

En V4, les commissions absorbent les gains de detention.
La reduction du turnover reste donc prioritaire.

### Proposition E14 : plan factoriel

| Facteur | Reference | Variante |
|---|---|---|
| A - Gamma | 0.99 | 0.995 |
| B - Actions | E5d | E10d |
| C - Features | Base | Volatilite E12d |
| D - Target update | 250 | 1000 |
| E - Historique | Croissant | Six mois glissants |

Plan complet propose :

- 32 configurations.
- 4 fenetres internes.
- 3 graines initiales : 42, 43, 44.
- 384 entrainements maximum.
- 30 720 000 interactions maximum.
- Confirmation ulterieure avec davantage de graines.

Les experiences historiques ne seront reutilisees
que si leur protocole est strictement identique.

E14 reste exploratoire. Aucun acces au jeu officiel
pour la selection des configurations.


### Reproductibilite E13

Commande de verification :

```bash
uv run python -m src.verify_e13_reproducibility
```

Verification locale validee le 1er decembre 2026 :

- 36/36 empreintes SHA-256.
- 9/9 egalites exactes des poids finaux.
- 12/12 comparaisons appariees.
- Gain moyen E13j : +3.359625 points.
- Artefacts officiels inchanges.

La verification necessite les poids experimentaux conserves localement dans models/.
Le generateur initial des graphiques comparatifs reste a archiver.
