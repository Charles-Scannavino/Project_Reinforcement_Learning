# Analyse complémentaire plan

## Statut et séparation scientifique

Le modèle officiel DDQN E5d, graine 42, est figé au commit scientifique `10ce550`, avec le CSV `eval/evaluation_results.csv` publié avant ces travaux. Rendement officiel +8,927 %, marché +21,12 %, excès -12,193 points. Ne pas modifier ses poids, sa configuration, sa période ni le CSV officiel. Les nouvelles expériences sont exploratoires et postérieures au test officiel. Aucun classement de nouvelles configurations à partir des performances de cette période. L'énoncé demande un ou deux algorithmes pour le projet évalué ; les autres algorithmes sont des comparaisons facultatives, non des bonus de note garantis.

## 6E — Diagnostic du modèle figé

Première implémentation : `src/analyze_final.py`, `src/plot_experiments.py`, `tests/test_analysis.py`. Les scripts ont été validés localement sur V4 : 58 tests, Ruff conforme, 5 CSV et 14 PNG générés. Les résultats détaillés sont ci-dessous. Tester d'abord V4 (désormais dans le réentraînement final) ; ensuite reproduire uniquement le modèle officiel figé pour comprendre ses décisions, jamais pour sélectionner des modèles. Vérifier la concordance des six colonnes avec les fichiers publiés, 743 transitions par épisode, les poids et les données originales inchangés. Les dix épisodes rejouent les mêmes prix.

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

Les phases 8 et 9 ne sont pas encore implémentées. Le plan et les paramètres sont des propositions de recherche, non des résultats expérimentaux.

## Phase 6E — Diagnostic approfondi du modèle figé (28 novembre 2026)

**Statut : V4 validée localement, diagnostic officiel à réaliser.** Branche `phase-6e-deep-analysis` issue du commit officiel `10ce550`. Le modèle E5d, sa configuration, les poids et le CSV officiel restent inchangés. Les scripts `src/analyze_final.py`, `src/plot_experiments.py` et `tests/test_analysis.py` sont publiés au jalon `6ee3ac6` ; formatage local réussi, Ruff conforme, 58 tests réussis en 2,26 s (52 historiques + 6 nouveaux). Aucun nouvel entraînement ; cumul inchangé de 103 entraînements et 8 240 000 interactions hors smoke tests.

La reproduction V4 correspond au CSV du contrôle technique initial, avec dix épisodes complets de 743 décisions, soit 7 430 décisions et 7 440 observations de trajectoire attendues (reset inclus). Les contrôles du script confirment les poids et le CSV source inchangés. Cinq CSV et 14 PNG ont été générés localement : dix graphiques expérimentaux et quatre graphiques V4. Publication et vérification des fichiers complets encore à effectuer.

| Indicateur (moyenne des 10 épisodes) | DDQN final | Marché |
|---|---:|---:|
| Rendement cumulé non arrondi par épisode, moyenne (%) | -14,0527 | -1,5434 |
| Maximum Drawdown (%) | 14,6178 | 6,4517 |
| Volatilité horaire (%) | 0,36106 | 0,27111 |
| Sharpe horaire (rf=0) | -0,05464 | -0,00637 |
| Sortino horaire (rf=0) | -0,07120 | -0,00892 |

Moyennes calculées à partir des valeurs affichées dans le journal local ; précision limitée par l'affichage, à vérifier sur les CSV publiés. Les rendements du CSV enseignant sont arrondis à deux décimales de pourcentage par épisode. V4 est incluse dans le réentraînement final ; diagnostic rétrospectif in-sample, pas une validation indépendante. Dix épisodes sur les mêmes prix, pas dix marchés indépendants.

| Position cible | Décisions | Fréquence (%) |
|---|---:|---:|
| Short -100 % | 4 449 | 59,8789 |
| Cash | 0 | 0 |
| Long +50 % | 0 | 0 |
| Long +100 % | 1 800 | 24,2261 |
| Long +200 % | 1 181 | 15,8950 |

L'agent change de position 5 661 fois sur 7 430 décisions (76,1911 %, 566,1 par épisode, transition initiale comprise). Position cible moyenne -3,8627 %, exposition réelle nette moyenne au début de l'heure -4,0085 %, exposition réelle absolue moyenne 115,8421 %. Somme moyenne des variations absolues de position cible : 1 335,5 (unités de ratio de position). Ce proxy n'est ni le turnover monétaire ni un montant de frais. Drawdown environ 2,27 fois celui du marché et volatilité environ 33 % supérieure. L'agent n'utilise jamais Cash ni Long +50 % sur V4 ; l'exposition nette proche de zéro masque de fortes expositions opposées. Les coûts et mauvais choix directionnels sont des hypothèses à investiguer, pas des causes démontrées. Les fréquences des dix épisodes ne constituent pas des observations indépendantes.

**Prochaine étape :** publier le code formaté, les cinq CSV et les 14 graphiques après contrôle local ; reproduire uniquement le modèle figé sur la période officielle pour expliquer ses décisions, avec sorties séparées et vérification de concordance avec le CSV officiel. Aucun nouvel apprentissage ni choix d'hyperparamètres sur le test. Mesures exactes des frais/intérêts et du turnover monétaire, reproduction sur installation neuve, puis E8 à E13 et autres algorithmes du cours restent à réaliser. Les nouvelles expériences post-test sont exploratoires ; elles ne remplacent pas le résultat de remise. La soutenance et la remise restent à préparer.
