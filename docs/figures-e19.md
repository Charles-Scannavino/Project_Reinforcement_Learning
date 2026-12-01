# E19 · Six groupes de figures scientifiques

Trois PNG nouveaux et six PNG historiques forment cette sélection. Les axes et les unités appartiennent au protocole indiqué dans chaque groupe.

## 1. Chronologie et portée des comparaisons

![Entraînement croissant avant chaque validation et période officielle réservée](../results/e19/chronologie.png)

Les quatre validations précèdent le 17 août 2026 UTC. E13j et le facteur E d’E14 limitent l’historique d’entraînement à six mois ; les bornes de validation restent les mêmes. E14bis change les initialisations sur ces quatre périodes.

## 2. Baselines et compromis financiers

![Moyennes et écarts-types sur douze cellules par agent ou règle simple](../results/e19/baselines.png)

Les barres d’erreur mesurent la dispersion des rendements sur les douze cellules. Le short bénéficie notamment de la baisse de V2. Une position constante réutilise la même trajectoire pour ses trois graines.

![Rendement, drawdown et coût des politiques E8 à E13 et références](../results/e19/compromis.png)

E13j maximise la moyenne, E10d contient risque et frais, E12d conserve des commissions élevées. La couleur mesure des USDT pour un capital initial de 1 000 USDT. Les extrêmes de chaque politique figurent dans [T3](../results/e19/T3_leviers.csv).

## 3. Facteurs et interactions E14

![Effets principaux et interactions des cinq facteurs](../results/combined_optimization/diagnostics/figures/effets_factoriels.png)

Les effets comparent les deux niveaux d’un facteur. Les interactions comparent deux différences, toutes les autres dimensions étant moyennées. [Classement et effets](../results/e19/T4_factoriel.csv).

## 4. Filtres et robustesse aux nouvelles graines

![Six gains appariés et intervalles bootstrap E14bis](../results/confirmation_post_e16/diagnostics/contrastes.png)

![Gain primaire par fenêtre, par graine et après chaque retrait](../results/confirmation_post_e16/diagnostics/stabilite.png)

Le premier contraste (combiné E5d moins glouton E5d) est confirmatoire. Les autres sont descriptifs. Un intervalle ne renseigne ici que sur la variation entre initialisations à marché fixé.

## 5. Architecture et attribution du déficit E17

![Douze gains de Dueling contre E10d](../results/e17_dueling/diagnostics/gains_apparies.png)

![Détention, commissions, intérêts et écart net par fenêtre](../results/e17_dueling/diagnostics/attribution_par_fenetre.png)

La cellule V1/44 concentre les commissions ; la détention domine le déficit moyen de V2. Le gain de V4/43 correspond à deux rendements absolus négatifs.

## 6. Modèle officiel et marché

![Portefeuille E5d gelé et marché sur le mois officiel](../figures/official/portfolio_vs_market.png)

La courbe provient de l’archive de l’évaluation officielle. Les dix épisodes partagent un seul chemin de prix. [Chiffres de remise et diagnostics comptables](../results/e19/T7_officiel.csv).
