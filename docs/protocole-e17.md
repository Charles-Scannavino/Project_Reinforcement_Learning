# E17 · Dueling DDQN apparié aux douze témoins E10d

Protocole exploratoire préparé le 1er décembre 2026. **Le lancement attend une autorisation distincte.** Question primaire : à budget identique, la décomposition valeur–avantages de la tête Q améliore-t-elle le rendement net du DDQN E10d glouton sur les mêmes couples fenêtre–graine ?

## Plan figé pour la proposition

Une configuration (`01000`), quatre fenêtres internes V1–V4 et trois graines 42, 43, 44. Chaque cellule reprend sa ligne du plan E14 et son témoin E10d compatible, identifié par son SHA-256 dans l’audit historique. Les douze rendements, coûts et drawdowns témoins proviennent du diagnostic E14. Douze nouveaux poids Dueling, douze validations, 80 000 interactions et 19 751 mises à jour par cellule, soit 960 000 interactions et 237 012 mises à jour. Ordre séquentiel CPU à un thread. L’ordre de grandeur initial est de 4 à 6 minutes de calcul, à mesurer pour cette nouvelle tête.

E10d utilise les variables de base, un historique croissant, sept positions dans l’ordre `[-1, -0.5, 0, 0.25, 0.5, 0.75, 1]`, γ = 0,99, Adam à 0,0001, deux couches ReLU de largeur 128, replay uniforme de 50 000 transitions, minibatch de 64, départ à 1 000 interactions puis une mise à jour toutes les quatre interactions, synchronisation cible toutes les 250 mises à jour. Exploration et décroissance historiques sur 40 000 pas, plancher ε = 0,1. Checkpoint Last, pas de pénalité de turnover. Chaque entraînement s’arrête à la veille de la fenêtre de validation. Le contrôle chronologique exclut toute observation de validation à partir du 17 août 2026 UTC. La politique de validation est gloutonne, avec les coûts historiques et 1 000 USDT au départ en cash.

## Comparaison d’architecture

Le DDQN historique prédit directement sept Q. E17 conserve les deux couches partagées et calcule `Q(s,a) = V(s) + A(s,a) − moyenne_actions(A(s,·))`. À graine égale, le tronc et la tête à sept sorties ont la même initialisation que dans E10d. La tête scalaire V ajoute 129 paramètres, soit 18 568 paramètres entraînables contre 18 439. Le réseau cible est une copie sans gradient du réseau en ligne. L’agent hérite du même calcul de cible Double DQN, du replay, de l’exploration et de la mise à jour des poids.

## Mesures et interprétation proposées avant lancement

Calculer Dueling moins E10d dans chacune des douze paires. L’estimation primaire est le gain moyen de rendement net en points, équipondéré sur les douze blocs. Publier les douze rendements de chaque bras, médiane, écart-type, minimum, maximum, gains par graine et par fenêtre. Comparer les drawdowns maximaux par épisode, commissions et turnover. Conserver les trajectoires terminales et chaque perte. Aucun arrêt ni sélection de graine selon le rendement. Une cellule manquante suspend le bilan apparié.

Les trois initialisations et les quatre marchés déjà explorés limitent la portée des observations. Une moyenne positive justifierait de discuter une confirmation ultérieure. Elle n’autorise ni promotion du modèle ni conclusion sur un marché indépendant. Le budget, les témoins et les critères descriptifs doivent rester fixes pendant la campagne.

## Commandes depuis la racine

Contrôle en lecture seule du plan et des témoins :

```powershell
uv run python -m studies.run_dueling_e17
```

Tests synthétiques du moteur, sans entraînement de campagne :

```powershell
uv run python -m pytest -q tests/test_dueling_e17.py
```

Commande réservée au futur lancement autorisé et à la reprise de cette même campagne :

```powershell
uv run python -u -m studies.run_dueling_e17 --run
```

Le moteur réserve `results/e17_dueling/` aux nouvelles cellules. Il valide les fichiers d’une cellule terminée avant de la réutiliser, protège le lot par un verrou et publie chaque cellule complète par renommage atomique. Une interruption en cours de cellule impose de reprendre cette cellule depuis son début. Les sorties comprennent par cellule le poids local, sa configuration, son historique et sa comptabilité, puis les douze paires et les tableaux agrégés. Les poids restent locaux. [Agent](../studies/dueling_e17.py) · [Moteur](../studies/run_dueling_e17.py) · [Tests](../tests/test_dueling_e17.py).
