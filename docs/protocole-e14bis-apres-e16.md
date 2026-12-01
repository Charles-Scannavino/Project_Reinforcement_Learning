# E14bis · Confirmation des politiques après E16

Proposition soumise à autorisation le 1er décembre 2026. La question primaire est de savoir si le gain du filtre combiné sur E5d persiste sur de nouvelles graines d’apprentissage, à données de marché fixées. Le plan antérieur à E15/E16 reste archivé dans `results/combined_confirmation`. Le nouveau plan est dans `results/confirmation_post_e16`.

## Modèles et comparaisons

| Poids à entraîner | Politiques évaluées sur chaque poids | Rôle |
|---|---|---|
| E5d (`00000`) | Glouton, filtre combiné, confirmation seule | Comparaison primaire entre combiné et glouton sur les mêmes poids. La confirmation seule a maximisé la moyenne E15, avec une forte dépendance à la graine 44. |
| E10d (`01000`) | Glouton | Référence de stabilité E14/E16, positive sur les quatre fenêtres E14. |
| `11010` | Glouton, seuil seul | Candidat E15 retenu par le gain sur sa pire fenêtre. La comparaison au glouton isole l’effet du seuil. La comparaison à E10d mesure le résultat de la politique complète à sept actions. |

Un seul contraste primaire. Les secondaires prévus sont E5d avec confirmation seule contre E5d glouton, `11010` avec seuil contre son glouton, E10d glouton et E5d combiné, ainsi qu’E5d combiné contre E10d glouton. Publier leurs résultats quel que soit le résultat primaire. Les ensembles E16 échouent aux critères de leur groupe. La combinaison `10111` reste documentée en E14/E15 (−5,96 % en V4 en politique gloutonne) et arrive derrière les candidats retenus au départage E15. Ces choix fixent le budget à trois configurations de poids.

## Unité d’analyse et règle de décision

Sept nouvelles graines 45 à 51, identiques pour les trois configurations. Chaque graine conserve les quatre fenêtres V1–V4, les mêmes observations internes et tous les candidats. Les graines 42 à 44 servent uniquement à décrire la sélection antérieure. La graine 44 reste dans les rapports historiques. Les poids sont propres à chaque fenêtre et chaque graine. Les hyperparamètres, l’ordre des actions, les données, le checkpoint Last et le budget de 80 000 interactions proviennent de la ligne E14 correspondante. Le capital initial est de 1 000 USDT, en cash. Les filtres réutilisent le code E15, seuil relatif de 0,10 et deux confirmations successives pour le combiné.

Pour chaque fenêtre et graine, calculer le rendement net du combiné moins celui du glouton E5d en points. Calculer le gain de chaque graine par moyenne équipondérée de ses quatre fenêtres, puis la moyenne des sept gains. Publier médiane, écart-type, pire paire, gains par fenêtre et par graine, drawdown, frais, turnover, expositions et faillites. Pour l’intervalle percentile à 95 %, rééchantillonner les sept graines entières avec remise, 10 000 tirages, générateur NumPy `default_rng(20261201)`. L’intervalle décrit l’incertitude entre initialisations sur quatre périodes déjà exploitées.

La conclusion primaire « confirmé sur ces fenêtres » exige **toutes** les conditions suivantes, fixées avant les entraînements.

1. Borne inférieure de l’intervalle à 95 % du gain net strictement positive.
2. Gain moyen strictement positif dans au moins trois fenêtres sur quatre et pour au moins quatre graines sur sept.
3. Gain moyen des six autres graines strictement positif pour **chacun** des sept retraits possibles. Publier le minimum et les sept valeurs. Ce contrôle répond à l’observation E15 où le gain primaire tombait à −0,224 point après retrait de la graine 44.
4. Commissions et turnover moyens strictement inférieurs au glouton E5d, drawdown maximal moyen au plus égal à celui du glouton. Les écarts absolus inférieurs ou égaux à 10⁻⁹ sont traités comme des égalités.

Si une condition échoue, rendre la conclusion « critères non atteints ». Aucun remplacement de candidat, réglage des seuils, ajout de graines ou arrêt pour performance pendant la campagne. Toute faillite compte avec son résultat terminal. Une paire manquante pour raison technique suspend la conclusion jusqu’à sa récupération documentée. Rapporter les résultats secondaires et leurs analyses de sensibilité à titre descriptif.

## Budget et exécution proposés

Trois configurations × sept graines × quatre fenêtres donnent **84 entraînements uniques**, 6 720 000 interactions et 1 659 084 mises à jour. Les six politiques produisent **168 bilans financiers** sur 28 blocs appariés. Les poids E5d et `11010` servent à plusieurs règles sans entraînement supplémentaire. Estimation séquentielle de 23,2 minutes de calcul d’entraînement à la moyenne E14, ou 24,0 minutes en appliquant son 90e percentile à chaque cellule. Prévoir en plus les diagnostics, les vérifications, les écritures et les éventuels aléas de charge.

Un processus CPU à un thread est le scénario de référence. Un éventuel benchmark, à autoriser séparément, comparerait 1, 2 et 4 processus sur une même petite charge synthétique déterministe, avec sorties isolées, empreintes des tenseurs, égalité des métriques, mémoire et débit global mesurés. La parallélisation exigerait un débit supérieur, des sorties reproductibles et une mémoire disponible suffisante. Le budget annoncé repose sur le scénario séquentiel. Le benchmark et l’entraînement ont des décisions de lancement distinctes.

Le manifeste proposé associe chaque politique à son poids et consigne les empreintes des entrées, des plans et de cette règle de décision. En exécution, un agrégateur unique consignera les cellules terminées, les temps de calcul et les empreintes des poids, avec reprise sur les seuls identifiants manquants après contrôle. Le test officiel est réservé à l’évaluation de l’enseignant. Les six artefacts du gel `10ce550` sont contrôlés avant et après la campagne.
