# Avancement du projet de Deep Reinforcement Learning

**27 novembre 2026 · Version 1.4 · Phase 2 terminée**  
**Équipe** — Binôme constitué. Charles Scannavino a ajouté son binôme au dépôt privé. Le nom du second membre reste à renseigner pour la remise.  
**Échéance** — Code et `evaluation_results.csv` à remettre avant le passage du binôme, à la dernière séance. Date et heure à confirmer.  
**Repères** — [Consignes et protocole](./CONTEXT.md) · [Dépôt GitHub](https://github.com/Charles-Scannavino/Project_Reinforcement_Learning)

## 1. État vérifié au 27 novembre

- [x] Lu `Project_Instruction_New_Class.ipynb`, les six supports de cours et les sept TD. Identifié cinq corrigés et deux notebooks d’exercices à compléter (TD6 et TD7).
- [x] Retenu `Project_Instruction_New_Class.ipynb` comme référence pour toutes les exigences du projet. Relevé le barème, les livrables, la fenêtre de test et le format exact de sortie de `evaluate_agent`.
- [x] Préparé `CONTEXT.md` et ce journal à partir des modèles fournis, puis ajouté les deux documents à la racine du dépôt privé.
- [x] Vérifié l’accès au dépôt depuis l’installation GitHub autorisée. Il était vide avant l’ajout de ces deux documents.
- [ ] Consigner le nom du second membre pour la remise et répartir les tâches. Le choix de l’agent reste ouvert. **DQN puis, selon le diagnostic, Double DQN** est une proposition.
- [x] Environnement Python 3.12 et dépendances verrouillées installés ; importations PyTorch et TradingEnv validées. Configuration publiée au commit `78eac03` sur la branche de développement.
- [x] Notebook officiel : 22 cellules relues, copie locale vérifiée par SHA256.
- [x] Téléchargement Binance et contrôles exécutés : 9 672 bougies brutes, 8 760 pour l’historique d’entraînement, 744 pour le test officiel ; aucune heure manquante ni doublon, OHLCV cohérents.
- [x] Découpage interne créé : 8 016 bougies d’entraînement et 744 de validation, sans recouvrement.
- [x] Pytest : 10 tests réussis (0,37 s), dont quatre contrôles d’intégrité, un contrôle de séparation et cinq interactions avec TradingEnv.
- [x] Corrigé les alertes Ruff `I001` et `RUF059` dans `tests/test_trading_env.py`. Vérification finale : `All checks passed!` et 10 tests Pytest réussis en 0,35 s.
- [x] Publié les quatre scripts et tests validés au commit `3dda73b` sur `main` et la branche de développement ; présence des quatre fichiers vérifiée sur GitHub.
- [ ] Implémenter et entraîner la baseline, optimiser, produire les résultats et réaliser la remise.

**Prochain jalon.** Obtenir une baseline DRL reproductible avec une courbe de rendement sur une validation antérieure au 17 août 2026. Cette mesure permettra de formuler la première hypothèse d’amélioration.

## 2. Conformité et preuves attendues

| Attente officielle | État | Preuve à joindre ou à référencer |
|---|---|---|
| Travail en binôme, une remise commune | Binôme constitué. Remise à préparer. | Deux noms et une version de remise identifiée |
| Un ou deux algorithmes de DRL du cours, implémentés et justifiés | À faire | Notebook ou scripts, choix expliqué et agent initial entraîné |
| Analyser la première version, optimiser sur preuves, comparer les essais | À faire | Configuration initiale, observation, hypothèse, résultats comparables et interprétation des échecs comme des réussites |
| Entraînement strictement antérieur au test fixe BTC/USDT horaire | Séparation des données vérifiée ; respect à contrôler dans le futur entraînement | Bornes UTC, journal de `validate_hourly`, 744 bougies attendues sur `[2026-08-17, 2026-09-17[`, absence de recouvrement |
| Exporter `evaluation_results.csv` pour l’agent final avec la fonction fournie | À faire | CSV final, six colonnes attendues et lien vers les poids ou la configuration évaluée |
| Remettre le code et le CSV avant le passage | À faire | Version transmise et preuve de dépôt une fois disponibles |
| Présenter au plus 10 minutes puis répondre aux questions | À faire | Support du binôme, comparaison baseline/final et répétition chronométrée |

Une case cochée signale une réalisation vérifiée. Pour les expériences, ajouter une commande, un chemin de résultat ou un identifiant de commit ainsi que la date. Les observations de trading commenceront avec les premiers essais.

## 3. Jalons de travail

| Ordre | Travail à réaliser | Critère de clôture |
|---|---|---|
| 1 · Cadrer | Compléter les noms pour la remise, choisir l’algorithme initial, convenir de la validation et préciser le lieu et le créneau de remise. | Choix consignés ici, hypothèses et paramètres de départ identifiés. |
| 2 · Préparer les données | Installer l’environnement de départ, télécharger les données Binance 1 h et exécuter les contrôles. Enregistrer bornes, nombres de bougies et éventuels manques. | Historique validé, variables causales, séparation chronologique vérifiée et première interaction avec `TradingEnv`. |
| 3 · Établir la baseline | Adapter l’agent à l’observation et aux indices des positions, séparer exploration et évaluation, sauvegarder la configuration et les poids. | Entraînement reproductible, courbe d’apprentissage, performance de validation et au moins un comportement observé à expliquer. |
| 4 · Expérimenter | À partir d’une observation, modifier un facteur à la fois. Comparer sur les mêmes dates avec les mêmes coûts, graines et budgets. | Tableau d’essais rempli, hypothèses confrontées aux résultats, justification du modèle retenu. |
| 5 · Évaluer et remettre | Figer l’agent final, le comparer à la baseline sur la fenêtre officielle, puis appeler `evaluate_agent` pour l’agent final. Conserver les sorties de comparaison sous des noms distincts. | `evaluation_results.csv` correspond à l’agent retenu. Le code et le CSV sont déposés ensemble avant le passage. |
| 6 · Présenter | Préparer le raisonnement à deux, illustrer un comportement de la baseline et montrer les effets mesurés des choix testés. | Présentation commune chronométrée à 10 minutes maximum et questions préparées. |

**Répartition à convenir.** Une personne peut prendre en charge l’environnement et l’évaluation, l’autre l’implémentation et le premier entraînement. Relire mutuellement la séparation des dates et la sélection d’actions. Interpréter les expériences et préparer la présentation ensemble.

## 4. Journal expérimental à remplir

La validation interne préparée va du 17 juillet 2026 inclus au 17 août 2026 exclu (744 bougies), après un entraînement limité à la période antérieure (8 016 bougies). Figer le protocole avant la première comparaison. La colonne « Écart » mesure la différence de rendement du portefeuille avec la baseline sur la même validation, en points de pourcentage.

| Essai | Hypothèse et changement isolé | Graines et budget | Rendement agent / marché | Écart avec la baseline | Interprétation et preuve |
|---|---|---|---|---|---|
| B0 · Baseline proposée | DQN, rejeu uniforme, réseau cible, positions et récompense de l’énoncé | À fixer | À mesurer | Référence | À exécuter |
| E1 · Variante candidate | Si les valeurs Q paraissent surestimées, tester Double DQN à largeur et budget identiques | Reprendre B0 | À mesurer | À calculer | À lancer si le diagnostic le justifie |
| E2 · À définir après B0 | Consigner l’observation avant de choisir le facteur à modifier | Reprendre B0 | À mesurer | À calculer | À renseigner |

Dans chaque entrée, ajouter le fichier de configuration, les dates exactes, la courbe ou le CSV et la décision de retenir ou d’écarter la variante. Les dix épisodes de l’évaluateur utilisent le même mois de marché.

## 5. Vérifications avant remise

- [ ] Vérifier qu’aucun ajustement de paramètres, de normalisation ou de sélection de modèle n’utilise la fenêtre officielle.
- [ ] Contrôler la correspondance entre l’indice renvoyé par `choose_action_eval(state)` et la position réellement prise.
- [ ] Vérifier la période du **17 août 2026 00 h 00 UTC inclus au 17 septembre 2026 00 h 00 UTC exclu**. Documenter toute fin d’épisode anticipée.
- [ ] Générer le CSV avec les poids de l’agent retenu. L’exemple de l’énoncé instancie un `RandomAgent` et enregistre dix épisodes. Conserver les sorties d’essai ailleurs pour éviter d’écraser le fichier de remise.
- [ ] Comparer l’en-tête exact à `episode,portfolio_return,market_return,excess_return,steps,total_reward`. Vérifier que les rendements sont en décimal et que `excess_return` est la différence portefeuille moins marché.
- [ ] Présenter les performances de la baseline et de l’agent retenu avec les mêmes règles d’évaluation. Expliquer un essai peu concluant s’il y en a eu.

**Découpage oral proposé.** Une minute pour la tâche et les données, deux pour l’algorithme et la baseline, quatre pour le diagnostic et les expériences, deux pour la comparaison finale, une pour les limites et la conclusion. Les questions suivent l’exposé.

## 6. Journal du binôme

| Date | Fait vérifié | Suite |
|---|---|---|
| 26 novembre 2026 | Consignes et supports analysés. Cadrage et suivi publiés à la racine du dépôt privé. Charles confirme la constitution du binôme et le choix du notebook de la classe comme énoncé de référence. | Convenir du premier algorithme, préparer les données et mesurer B0. |
| 27 novembre 2026 | Configuration publiée (`78eac03`). Pipeline de données et séparation exécutés localement ; 10/10 tests Pytest réussis. Ruff : deux alertes de style dans le test TradingEnv ; scripts de préparation déjà conformes. | Corriger le lint, relancer les tests, publier les scripts et tests sur la branche de développement. Puis choisir les paramètres B0 en binôme. |
| 27 novembre 2026 | Corrections Ruff terminées ; `uv run ruff check src tests` : aucune erreur ; `uv run pytest -v` : 10/10 en 0,35 s. | Publier les quatre fichiers locaux validés (`src/prepare_data.py`, `src/split_data.py`, `tests/test_data.py`, `tests/test_trading_env.py`) puis vérifier `main`. Aucun entraînement DRL exécuté. |
| 27 novembre 2026 | Phase 2 clôturée : commit `3dda73b` publié sur `main` et `phase-2-data-preparation`. Présence des quatre scripts et tests vérifiée. Dernière exécution locale : 10/10 tests réussis et Ruff sans erreur. | Choisir et implémenter la baseline DRL B0 ; comparer les performances sur la validation interne. Aucun entraînement ni test de performance officiel encore effectué. |
