# E19 · Plan de synthèse scientifique et de soutenance

**Proposition v2.24.** Construire la synthèse à partir des résultats gelés de B0 à E17, y compris E14bis. E18 reste reportée. La question directrice est de savoir quels choix améliorent le rendement après coûts, lesquels survivent à un changement de graine et ce que permet de conclure l’unique mois officiel. E19 porte sur la consolidation des preuves existantes.

## Déroulé proposé pour la soutenance

Objectif de répétition : 9 min 40 s pour une limite de 10 minutes. Le barème consacre 25 % à l’implémentation, 50 % à l’optimisation et 25 % à la présentation. Chaque diapositive porte une conclusion, une unité et son périmètre d’observation. [Cadre académique et MDP](protocol.md).

| Temps | Question traitée | Visuel et résultat à défendre |
|---|---|---|
| 0:00–0:45 | Quel problème économique résout l’agent ? | Schéma d’une décision horaire BTC/USDT : état causal, exposition cible, variation nette d’un portefeuille initial de 1 000 USDT. Situer cash, short et buy & hold. |
| 0:45–1:50 | Comment apprend-il et comment le mesurer ? | Schéma DQN puis DDQN : choix d’action par le réseau en ligne, valorisation par la cible. Frise entraînement, V1–V4, gel, mois officiel. Préciser le sens d’une paire fenêtre–graine. |
| 1:50–2:55 | Qu’a apporté l’optimisation initiale ? | B0, E1 et E5d sur une même grille V1–V4 : rendements moyens −11,27 %, −2,62 %, +0,28 %. Rappeler la sélection V4, les variantes E2–E7 et le coût de l’exploration. |
| 2:55–4:20 | Quelles optimisations ont changé risque et coûts ? | Nuage rendement/drawdown avec commissions pour E8–E13. E10d atteint +1,310 % et 6,315 % de drawdown, E12d +1,296 % avec 52,91 USDT de frais. E13j atteint +3,645 % avec forte dispersion. |
| 4:20–5:20 | Que montre la combinaison des facteurs ? | Plan E14 : 32 configurations × 12 blocs, dont 72 poids réutilisés. Montrer un effet principal (espace d’actions B, +0,876 point) et une interaction (B × historique E, −2,492 points), puis le compromis de 11010. |
| 5:20–6:50 | Économiser des transactions aide-t-il sur d’autres graines ? | E15 : gain combiné E5d +1,608 point, −0,224 après retrait de 44. E16 : moyenne des Q à sept actions −0,296 point face à E10d. E14bis : +3,400 points, IC [+1,737 ; +5,120], gain positif aux sept retraits, rendement absolu −1,886 %. |
| 6:50–7:50 | Une architecture plus riche aide-t-elle ? | Carte appariée E17 : 1 victoire sur 12, −6,647 points. Sur 1 000 USDT, −52,328 de détention et −14,107 de commissions supplémentaires expliquent presque tout le déficit. |
| 7:50–9:00 | Qu’a réellement rendu le modèle officiel gelé ? | Courbe archivée du portefeuille E5d et du marché sur le seul mois officiel : +8,93 % contre +21,12 %, drawdowns de 14,69 % et 7,71 %. Les dix épisodes partagent le même marché. |
| 9:00–9:40 | Quelle conclusion résiste aux contrôles ? | Le filtre réduit durablement le coût relatif d’E5d sur V1–V4 ; le rendement absolu du combiné y reste négatif sur les nouvelles graines. Le mois officiel et les douze paires Dueling répondent à deux questions distinctes. |

## Tables de preuve à assembler

| Table | Grain de la table et contenu | Source de référence |
|---|---|---|
| T1. Registre expérimental | Une ligne par famille, hypothèse, budget unique, fenêtres, graines, témoins, date de gel et statut. Dédupliquer les poids réutilisés et compter les évaluations à poids gelés séparément. Total au terme d’E17 : 1 015 entraînements et 84,56 M d’interactions hors essais courts et contrôles. | [Historique B0–E13](experiments.md), [plan E14](../results/combined_optimization/experiment_plan.csv), [plan E14bis](../results/confirmation_post_e16/entrainements.csv), [audit E17](../results/e17_dueling/diagnostics/audit.json) |
| T2. Sélection initiale | B0 DQN, E1 DDQN, E2 momentum, E3 taux d’apprentissage, E4 largeur, E5 exploration, E6 pénalité de turnover, E7 combinaison. Deux panneaux distincts : résultats V4 et robustesse des candidats effectivement comparés sur V1–V4. Inclure les règles simples sur les mêmes périodes. | [Sélection V4](../results/B0_E1_E2_E3_E4_E5_E6_E7_summary.csv), [synthèse et baselines](experiments.md) |
| T3. Leviers et compromis | E8 PER, E9 actualisation, E10 actions, E11 hyperparamètres, E12 variables, E13 stratégie, checkpoints et profondeur d’historique. Colonnes : référence, rendement moyen/médian, dispersion, drawdown, frais, turnover, pire fenêtre, effectif disponible pour chaque ratio. Conserver les échecs du PER et du choix de checkpoint E13i. | [Synthèse expérimentale](experiments.md), [diagnostics historiques](diagnostics.md), [résultats E13i et E13j](../README.md) |
| T4. Factoriel | Classement complet des 32 combinaisons en annexe, cinq effets principaux et dix interactions à deux facteurs avec leur définition. Distinguer effet moyen de B et efficacité de B à un niveau donné de E. | [Finances E14](../results/combined_optimization/diagnostics/financial_global.csv), [effets par bloc](../results/combined_optimization/diagnostics/factor_effects_paired.csv) |
| T5. Décisions et robustesse | Candidats E15, ensembles E16 et membres individuels sur 42–44 ; six politiques E14bis sur 45–51 dans un panneau distinct. Donner les dénominateurs (12 ou 28 paires), le seul contraste confirmatoire, son IC par rééchantillonnage des graines et les sept retraits. | [Comparaisons E15/E16](bilan-e15-e16.md), [contrastes et retraits E14bis](../results/confirmation_post_e16/execution/analyse.json) |
| T6. Architecture | Douze paires E17 et témoins E10d, frais et intérêts signés, pire paire, seule victoire et décomposition du P&L. Vérifier les unités des colonnes et la médiane des différences. | [Paires E17](../results/e17_dueling/diagnostics/finances_appariees.csv) |
| T7. Résultat officiel | Reprendre les dix lignes archivées, le rendement du marché, l’excès, le drawdown et l’activité. Joindre l’identifiant du gel et la distinction entre CSV de l’enseignant et métriques reconstruites. | [CSV de remise](../eval/evaluation_results.csv), [risque](../results/analysis/official/risk_metrics.csv), [coûts](../results/cost_analysis/official/cost_summary.csv) |

## Figures et annexes à préparer

1. Construire la frise des fenêtres et du gel à partir du protocole. Marquer explicitement les validations réutilisées et les deux groupes de graines.
2. Construire la figure des baselines et des compromis à partir de T2–T3. Unité rendement en %, dispersion en points, légende des frais en USDT. Montrer les comparateurs simples et la queue des pertes.
3. Réutiliser la [figure des effets factoriels E14](../results/combined_optimization/diagnostics/figures/effets_factoriels.png). Préparer une annexe des interactions et du classement complet.
4. Réutiliser les [IC des six contrastes](../results/confirmation_post_e16/diagnostics/contrastes.png) et la [stabilité du filtre](../results/confirmation_post_e16/diagnostics/stabilite.png). Le corps de l’exposé met en avant la comparaison primaire ; l’annexe conserve les secondaires.
5. Présenter la [carte E17](../results/e17_dueling/diagnostics/gains_apparies.png). Garder la [décomposition par fenêtre](../results/e17_dueling/diagnostics/attribution_par_fenetre.png) pour les questions sur les coûts extrêmes de V1 et la perte de détention de V2.
6. Reprendre la [courbe officielle archivée](../figures/official/portfolio_vs_market.png). Préparer en annexe les stress-tests historiques de frais, slippage et intérêts ; préciser que le simulateur 0.3.5 remplace les passifs d’intérêts à chaque pas.

## Ordre de réalisation et critères de remise proposés

1. Geler le registre T1 et la provenance des valeurs. Pour chaque chiffre, consigner chemin source, colonne, formule, unités, période, graines et effectif. Utiliser uniquement les résultats déjà enregistrés.
2. Assembler T2–T7 par identifiant de poids et couple fenêtre–graine. Vérifier les correspondances un à un, les signes des coûts, les budgets dédupliqués et les égalités comptables sur les tableaux utilisés. Réserver les IC préétablis à leur contraste et à leur population d’origine.
3. Produire les diapositives puis une annexe de résultats défavorables, des limites du simulateur et de reproductibilité. Documenter les tendances de régime, le petit nombre de graines, la multiplicité de la sélection exploratoire et la réutilisation des périodes.
4. Faire une répétition chronométrée. Pour chaque affirmation, retrouver la cellule ou la figure source et expliquer le comparateur. Vérifier les axes, l’arrondi, la lisibilité et la durée. Livrables proposés pour E19 : diaporama oral, annexes, registre des preuves et fiche de reproduction.
