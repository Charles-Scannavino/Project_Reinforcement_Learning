# E16 · Vote et agrégation des Q à poids gelés

Proposition préparée le 1er décembre 2026 après E15. La question primaire est de savoir si trois agents à sept actions, consultés sur l’état du même portefeuille, peuvent améliorer le rendement net d’E10d tout en réduisant ses coûts. Le protocole forme deux groupes fixés dans la v2.21 et ne réentraîne aucun modèle.

| Groupe | Membres E14, par ordre | Témoin principal | Positions cibles |
|---|---|---|---|
| Cinq actions | E5d (`00000`), E9d (`10000`), E13j (`00001`) | E5d | −1, 0, 0,5, 1, 2 |
| Sept actions | E10d (`01000`), `11010`, `11000` | E10d | −1, −0,5, 0, 0,25, 0,5, 0,75, 1 |

**Appariement et compatibilité.** Chaque groupe associe trois poids de la même fenêtre et de la même graine sur le jeu de caractéristiques de base. Les 72 empreintes des membres, l’ordre des positions et les dimensions des réseaux ont été vérifiés dans les 24 groupes fenêtre–graine. Les trois membres reçoivent l’observation commune, y compris les informations sur le portefeuille de l’ensemble. Le point de départ est cash.

**Méthodes.** Chaque membre vote pour l’indice de son Q maximal (premier indice en cas d’égalité interne). Le vote agrège les trois voix. L’autre méthode transforme les Q de chaque membre par `(Q − min) / (max − min)` dans l’état courant, puis calcule leur moyenne équipondérée. Une amplitude nulle donne un vecteur de zéros. En cas d’égalité après agrégation, l’ensemble garde la position en cours si elle est en tête, sinon choisit le premier indice en tête. Les filtres E15 sont réservés aux comparaisons de politiques complètes ultérieures.

**Critères fixés avant lancement.** Comparaison primaire entre la moyenne des Q du trio à sept actions et E10d glouton. Les autres contrastes sont secondaires. Pour être admissible face au témoin de son groupe, l’ensemble doit accroître le rendement moyen et celui d’au moins trois fenêtres sur quatre, réduire strictement les frais et le turnover moyens, et présenter un drawdown moyen au plus égal au témoin. Publier chaque comparaison face à chacun des trois membres, y compris les détériorations. Entre candidats admissibles, priorité au gain de la pire fenêtre puis au gain médian apparié. Conserver les éventuelles faillites. Un résultat négatif clôt aussi la campagne.

**Budget.** Deux groupes × deux méthodes × quatre fenêtres × trois graines (42–44) donnent 48 nouveaux épisodes et 144 comparaisons appariées, réalisés sur un processus CPU à un thread. Les mesures individuelles sont déjà disponibles dans les diagnostics E14. Aucun accès au test officiel pour la sélection. Les résultats évaluent les quatre marchés de développement déjà exploités.

**Exécution et analyse.** La commande `uv run python -m studies.evaluate_frozen E16` affiche le protocole. Après autorisation, l’option `--run` exécute la campagne. Les épisodes sont sauvegardés séparément et la reprise vérifie les empreintes du protocole. `uv run python -m studies.analyze_frozen E16` produit les diagnostics par fenêtre et par graine et le graphique primaire. E14bis sera figée après lecture de ces résultats, avec sept nouvelles graines appariées et un budget calculé sur l’union des modèles nécessaires.
