# Contexte du projet de Deep Reinforcement Learning

**État consolidé au 1er décembre 2026 · v3.0.1 · E19 clôturée.**

**Equipe : Charles Scannavino et Jonathan Bouniol.**

## Recommandations finales et choix des modèles

**Pour la remise**, la référence est le poids E5d gelé avant l’évaluation officielle. Ses dix épisodes partagent le même mois de prix ; le rendement moyen de +8,927 % s’interprète face aux +21,120 % du marché sur ce mois. Conserver les six artefacts du gel `10ce550`.

**Pour interpréter les expériences**, garder l’unité de comparaison. Le maximum d’E13j (+32,752251 % sur V3/44) concerne une cellule interne. Pour les futurs travaux à sept positions, retenir E10d comme témoin apparié par fenêtre et par graine : il associe une dispersion de 3,711 points à des coûts modérés sur 42–44. Sur 45–51, son rendement moyen devient −1,365 %, ce qui borne la portée de cette recommandation.

**Pour poursuivre le filtrage**, conserver le combiné E5d et son témoin glouton sur les mêmes poids. E14bis étaye un gain entre initialisations sur V1–V4. Une généralisation à d’autres régimes de marché demanderait de nouvelles périodes. [Comparaison chiffrée des candidats](Analyse%20compl%C3%A9mentaire%20plan.md#recommandations-finales-et-choix-des-mod%C3%A8les).

Le commit source de la synthèse est `f3ce6335870f7d335c0e09d930e8f2ff48fffd5f`. Chaque entrée lue est associée à son objet Git et à son SHA-256 canonique. Le calcul déduplique les témoins entre phases. La prochaine étape du projet concerne la soutenance, à préparer séparément. [Bilan et méthode](docs/bilan-e19.md) · [Registre de provenance](results/e19/sources.csv).

## Portée de la comparaison E17 · v2.24

E17 isole la tête Dueling du DDQN sur les douze couples historiques d’E10d. Les quatre fenêtres et les trois graines donnent toutes un écart moyen défavorable. L’écart apparié moyen est de −6,647 points, la médiane de −5,999 et l’écart-type de 6,271. La seule paire gagnante (V4, graine 43) correspond à deux rendements absolus négatifs. Le gel officiel reste celui d’E5d au commit `10ce550`.

E19 réunira le bilan officiel archivé, les explorations internes et la confirmation E14bis sur les nouvelles graines dans des tableaux distincts. [Bilan E17](docs/bilan-e17.md) · [Plan E19](docs/plan-e19.md).

## Portée de la confirmation E14bis · v2.23

E14bis a changé les graines d’apprentissage (45 à 51) et conservé les quatre périodes internes utilisées en E14/E15/E16. Le bootstrap porte sur les initialisations à marché fixé. Sur 28 blocs, le filtre combiné E5d gagne 3,400 points face au même poids glouton, IC à 95 % [+1,737 ; +5,120]. Les sept critères préétablis sont satisfaits. Le rendement absolu moyen reste de −1,886 %. Le seuil sur 11010 atteint +1,287 % en moyenne ; sa comparaison avec E10d demeure incertaine.

L’expérience suivante proposée porte sur douze paires Dueling DDQN contre E10d, avec les graines historiques 42–44. Le gel officiel reste au commit `10ce550`. Le moteur E17 utilise des modules dédiés et attend une autorisation de lancement. [Conclusions E14bis](docs/bilan-e14bis.md) · [Protocole E17](docs/protocole-e17.md).

Les sections historiques conservent les résultats et les décisions de leur époque.

## Décisions de trading à poids gelés · v2.22

E15 et E16 isolent l’effet de la règle de décision sur des modèles déjà entraînés. E5d avec filtre combiné gagne 1,608 point par rapport à son propre témoin, avec 66,6 % de commissions en moins. La moyenne des Q à sept actions perd 0,296 point face à E10d, malgré un drawdown moyen inférieur de 1,620 point. Le signe du gain E15 change lorsqu’on retire la graine 44. La prochaine confirmation proposée porte donc sur de nouvelles graines appariées, sur les mêmes périodes de développement. [Bilan consolidé](docs/bilan-e15-e16.md).

## État scientifique · v2.21

E14 croise cinq facteurs binaires entre quatre fenêtres de développement et les graines 42, 43 et 44. Les 384 cellules ont été auditées. Les six références E5d, E9d, E10d, E11i, E12d et E13j apportent 72 modèles historiques. Les 26 combinaisons restantes apportent 312 nouveaux entraînements de 80 000 interactions. Six reproductions hors grille vérifient l’égalité des poids avec les témoins historiques.

E13j obtient la plus forte moyenne (+3,645 %) avec une médiane de +0,161 % et un écart-type de 15,263 points. E10d gagne dans les quatre fenêtres. Parmi les combinaisons nouvelles, `11010` réduit le drawdown et les frais, tandis que `10111` présente la meilleure médiane des deux (+2,357 %). Les fenêtres déjà exploitées servent à la comparaison interne. Le modèle officiel E5d et son périmètre d’évaluation restent gelés à `10ce550`.

L’ordre de travail adopté est E14, E15, E16, E14bis puis E19. Les phases E17 et E18 sont reportées. Les poids gelés et les données de développement serviront au filtrage des décisions et aux ensembles. [Classement complet, critères de sélection et protocoles proposés](Analyse%20compl%C3%A9mentaire%20plan.md).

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
**Sujet de l’enseignant** — *Deep Reinforcement Learning in Trading Environment*  
**Binôme** — Charles Scannavino et Jonathan Bouniol.  
**Repères** — [Dépôt GitHub](https://github.com/Charles-Scannavino/Project_Reinforcement_Learning) · [Suivi des travaux](./AVANCEMENT.md)

## 1. Objectif et source des consignes

À chaque heure, l’agent observe le marché BTC/USDT et l’état de sa position, puis choisit quelle fraction du portefeuille exposer au bitcoin dans un simulateur. Le binôme doit implémenter un ou deux algorithmes de DRL étudiés en cours, entraîner une première version de l’agent, analyser son comportement et mesurer l’effet de modifications motivées par ces observations.

Les exigences du projet sont celles de `Project_Instruction_New_Class.ipynb`. Les six séances et les sept TD servent d’appui pour choisir, implémenter et diagnostiquer l’agent. Les sections suivantes documentent les décisions expérimentales exécutées et les choix restant à formaliser en binôme.

**Question de travail proposée.** Sur une période tenue à l’écart de l’entraînement, une modification de l’agent améliore-t-elle le rendement du portefeuille après coûts par rapport à sa première version ? Quels changements de comportement expliquent le résultat ?

## 2. Exigences, livrables et notation

| Élément | Attente de l’enseignant |
|---|---|
| Équipe | Exactement deux étudiants, sauf dérogation individuelle déjà accordée. Une remise et une présentation communes. |
| Implémentation · 25 % | Choisir et justifier un ou deux algorithmes de DRL du cours. Implémenter un agent fonctionnel, l’entraîner et établir la performance initiale de référence (*baseline*). |
| Optimisation · 50 % | Analyser les premiers résultats, identifier une limite, proposer des modifications justifiées, conduire des expériences systématiques et comparer avec la baseline. Expliquer les réussites comme les essais infructueux. |
| Présentation · 25 % | Expliquer le choix algorithmique, les résultats initiaux, le raisonnement, les expériences et les conclusions. **10 minutes maximum par binôme**, suivies de questions. |
| Remise | Déposer les notebooks Jupyter ou scripts Python couvrant implémentation, entraînement, optimisation et évaluation, ainsi que **`evaluation_results.csv`** produit par la fonction fournie pour l’agent final. |
| Calendrier | Remettre le code et le CSV **avant le passage du binôme**, lors de la **dernière séance**. Date calendaire, durée des questions et plateforme de remise à confirmer. Aucun rapport écrit demandé. |
| Bonus | Les trois premières équipes selon la performance de l’agent sur l’évaluation remise reçoivent chacune un bonus de **10 % sur la note du projet**. L’énoncé ne précise pas la formule exacte du classement. |

## 3. Données et séparation temporelle

Le notebook télécharge les bougies horaires de **BTC/USDT sur Binance** via l’API publique, sans clé. Chaque bougie contient l’ouverture, le plus haut, le plus bas, la clôture et le volume (OHLCV). Toutes les bornes ci-dessous sont en UTC, à 00 h 00. La borne de gauche est incluse et celle de droite exclue.

| Usage | Début inclus | Fin exclue | Volume attendu | Statut |
|---|---|---|---:|---|
| Historique initial pour les indicateurs | 10 août 2025 | 17 août 2025 | 168 heures | Sept jours supplémentaires dans le notebook |
| Historique d’entraînement | 17 août 2025 | 17 août 2026 | 8 760 bougies | Un an par défaut, plage modifiable en restant avant le test |
| **Évaluation officielle** | **17 août 2026** | **17 septembre 2026** | **744 bougies** | **Fenêtre commune imposée** |

La dernière bougie incluse dans le test ouvre le **16 septembre 2026 à 23 h 00 UTC**. Les 744 bougies représentent la grille horaire attendue. Le CSV enregistre séparément le nombre d’actions effectivement jouées dans chaque épisode. Les volumes du tableau ont été confirmés par le téléchargement et les contrôles exécutés le 27 novembre 2026 : 9 672 bougies brutes, 8 760 bougies d’entraînement et 744 d’évaluation, sans heure manquante ni doublon.

**Contrôles prévus dans le notebook.** `validate_hourly` compare l’index à la grille horaire attendue et vérifie l’ordre des dates, les doublons, les valeurs finies, les prix strictement positifs, la cohérence des plus hauts et plus bas et les volumes positifs ou nuls. La séparation impose `df_train.index.max() < df_eval.index.min()`. Les indicateurs utilisent seulement les bougies disponibles à l’instant de la décision.

**Découpage expérimental préparé le 27 novembre.** Dans l’année fournie, `train_inner.pkl` contient 8 016 bougies du 17 août 2025 au 17 juillet 2026 exclu ; `validation.pkl` contient 744 bougies du 17 juillet au 17 août 2026 exclu. Les deux ensembles reconstituent exactement `train.pkl`. Le choix de validation interne est méthodologique et non imposé par l’enseignant ; à confirmer en binôme avant les expériences. Ajuster toute normalisation uniquement sur l’entraînement interne. Réserver le test officiel aux modèles figés, sans sélection de modèle ni ajustement sur cette période.

### 3.1. Préparation reproductible

L’environnement est défini par `pyproject.toml`, `uv.lock`, `.python-version` et `.gitignore`, publiés au commit `78eac03`. Python 3.12 et les versions de référence du notebook sont opérationnels ; PyTorch 2.9.1 est ajouté pour les agents.

Les scripts et tests suivants ont été exécutés localement le 27 novembre. Après correction des imports et de la variable inutilisée dans le test TradingEnv, `uv run ruff check src tests` ne signale plus aucune erreur et `uv run pytest -v` retourne 10 tests réussis en 0,35 s. Les scripts et tests validés ont été publiés sur `main` au commit `3dda73b`, puis leur présence a été vérifiée sur GitHub :

| Commande | Rôle |
|---|---|
| `uv sync --locked` | Installer les dépendances verrouillées |
| `uv run python src/prepare_data.py` | Télécharger ou relire le cache daté, valider les bougies, calculer les cinq variables causales et exporter `data/processed/train.pkl` et `evaluation.pkl` |
| `uv run python src/split_data.py` | Produire `train_inner.pkl` et `validation.pkl` |
| `uv run pytest -v` | Contrôler les quatre ensembles, l’absence de recouvrement et les cinq actions de TradingEnv |
| `uv run ruff check src tests` | Vérifier le style et les erreurs statiques |

Les données générées, les modèles intermédiaires et l'environnement virtuel sont exclus de Git ; les poids définitifs et le CSV de remise sont publiés. Les quatre jeux de données ont 11 colonnes (OHLCV, date de clôture et cinq variables de marché). Les tests de séparation temporelle ne prouvent pas à eux seuls l’absence de toute fuite lors des futurs entraînements. Les notebooks locaux de référence ne sont pas publiés.

## 4. Ce que l’agent observe, décide et reçoit

| Élément | Configuration de départ dans `TradingEnv` |
|---|---|
| Observation de marché | Cinq variables. `feature_close` mesure la variation relative de clôture depuis l’heure précédente. `feature_open`, `feature_high` et `feature_low` sont divisées par la clôture de la bougie. `feature_volume` divise le volume par son maximum glissant sur 168 heures. |
| Observation du portefeuille | Deux variables dynamiques supplémentaires donnent la dernière position choisie et la position réelle courante. Avec les cinq variables de marché, l’observation de départ comporte sept valeurs. |
| Action | L’agent renvoie **l’indice** d’une position cible dans `POSITIONS = [-1, 0, 0.5, 1, 2]`. L’indice `0` sélectionne une position courte de −100 %, `1` une exposition nulle, `2` une exposition longue de 50 %, `3` de 100 % et `4` de 200 %. |
| Coûts simulés | Frais de transaction de 0,01 % et intérêt d’emprunt de 0,0003 % par pas horaire. Conserver les mêmes conditions pour comparer les agents. |
| Récompense de départ | $r_t=\ln(V_t/V_{t-1})$, où $V_t$ est la valeur du portefeuille après prise en compte des coûts. Un changement de récompense d’entraînement doit rester évaluable avec les mêmes métriques de portefeuille. |
| Fin d’épisode | La fin de l’historique tronque l’épisode. Une faillite peut le terminer plus tôt. Arrêter la boucle Gymnasium dès que `terminated` ou `truncated` vaut vrai et enregistrer le nombre de pas. |

L’énoncé autorise des expériences sur les variables d’entrée, la récompense, l’architecture, les hyperparamètres, l’entraînement et la liste des positions. Pour la baseline, conserver la configuration fournie permet de savoir ce que chaque modification apporte.

## 5. Apports des six séances et des sept TD

| Séance et supports | Notions et exercices | Application au projet |
|---|---|---|
| 1 · `Session 1(1).pdf` · `TD1_Answer.ipynb` et `TD2_Answer.ipynb` | Processus de décision markovien, rendement actualisé, Bellman, exploration ε-greedy. TD1 discrétise les observations de CartPole pour le Q-learning tabulaire. TD2 compare Q-learning et SARSA sur CliffWalking et passe à un réseau Q sur CartPole. | Définir observation, position et récompense. Réutiliser la boucle d’interaction et la distinction entre exploration en entraînement et sélection d’action en évaluation. |
| 2 · `Session 2.pdf` · `TD3_Answer.ipynb` | DQN stabilise l’apprentissage avec une mémoire de transitions et un réseau cible. Double DQN dissocie le choix et l’évaluation de la prochaine action. Le cours traite aussi du rejeu priorisé. Le TD implémente DQN et Double DQN sur CartPole. | Point de départ pour une baseline à cinq actions. Le TD compare aussi plusieurs exécutions et illustre l’importance des graines aléatoires. |
| 3 · `Session 3.pdf` · `TD4_Answer.ipynb` | REINFORCE apprend directement une politique stochastique. Le TD Blackjack pondère le gradient des log-probabilités d’action par le retour futur observé en fin d’épisode. | Autre agent admissible. Avec des épisodes de trading longs, examiner la variabilité des retours et des mises à jour. |
| 4 · `Session 4.pdf` · `TD5_Answer.ipynb` | A2C associe un acteur qui choisit l’action et un critique qui estime la valeur de l’état. Avantage, retours à plusieurs pas, GAE et entropie. Le TD LunarLander entraîne l’agent sur des segments de trajectoire. | Une politique peut produire cinq probabilités de position. Le critique permet d’estimer si un choix fait mieux que ce que l’agent attendait de cet état. |
| 5 · `Session 5.pdf` · `TD6_Question.ipynb` | PPO réutilise un lot de trajectoires et borne, dans son objectif, le rapport entre les probabilités des politiques nouvelle et ancienne. Le TD reprend LunarLander et prolonge A2C. | Piste pour étudier les mises à jour trop brusques d’une politique. Le calcul de l’objectif PPO est à compléter dans le notebook fourni. |
| 6 · `Session 6.pdf` · `TD7_Question.ipynb` | RL hors ligne, actions peu couvertes, imitation, IQL par régression expectile et CQL. Le TD exploite des trajectoires FourRooms avec Minari, compare l’imitation et CQL en bonus, et examine la couverture des actions. | Pour tester IQL ou CQL, il faudrait d’abord constituer un jeu figé de transitions avec actions et récompenses. Les bougies historiques du projet permettent déjà à DQN ou PPO de générer leurs propres trajectoires dans le simulateur. Le TD IQL contient des parties à compléter. |

Les TD1 à TD5 sont fournis en version corrigée. Les résultats de CartPole, Blackjack, LunarLander et FourRooms appartiennent aux exercices du cours. Les rendements du binôme seront mesurés sur l’environnement de trading.

## 6. Baseline et expériences proposées au binôme

**Point de départ implémenté — DQN du TD3.** Le réseau estime une valeur $Q(s,a)$ pour chaque position disponible. Une architecture à cinq sorties s’accorde directement avec les actions discrètes du notebook. La mémoire de rejeu et le réseau cible figurent déjà dans le corrigé. Adapter les dimensions à partir de l’environnement, la boucle d’entraînement et la méthode `choose_action_eval(state)`. Pour un DQN évalué sans exploration, celle-ci renvoie l’indice de la plus grande valeur Q.

| Si la baseline montre… | Expérience candidate | Comparaison à conserver |
|---|---|---|
| Des valeurs Q élevées alors que les retours de validation stagnent | Essayer Double DQN pour tester l’hypothèse d’une surestimation. Le réseau courant choisit l’action suivante et le réseau cible l’évalue. | Même largeur de réseau, mêmes entrées, mêmes graines et même budget. Le TD3 utilise 128 unités pour DQN et 64 pour Double DQN dans ses exemples. |
| Des mises à jour instables selon la graine | Modifier uniquement la fréquence de synchronisation du réseau cible ou uniquement le taux d’apprentissage. | Tracer les pertes et les rendements de validation, puis comparer leur dispersion. |
| De nombreux changements de position et une dégradation après coûts | Tester une pénalité de changement de position à l’entraînement. | Conserver les coûts du simulateur et comparer rendements nets, fréquence des changements et replis du portefeuille. |

Choisir les expériences après diagnostic. Pour chaque essai, conserver l’hypothèse, la seule modification testée, le budget en interactions, les graines, les résultats sur la même validation et la décision argumentée. Ajouter une position longue constante ou une politique aléatoire comme repère descriptif reste facultatif. La comparaison demandée porte sur le premier **agent DRL entraîné** et sa version optimisée.

### 6.1. Implémentation et diagnostic B0 (27 novembre 2026)

DQN avec réseau 7 → 128 → 128 → 5, ReLU, Adam (lr 0,0001), MSE, gamma 0,99, mémoire circulaire 50 000, batch 64, synchronisation cible toutes les 250 mises à jour, apprentissage toutes les 4 interactions dès le pas 1 000. Epsilon décroît de 1 à 0,05 sur 40 000 pas après le préremplissage. Position initiale nulle en validation interne et entraînement ; fin de fenêtre traitée comme terminale. Les agents Random, Buy & Hold et Cash servent de repères. Les scripts de B0 ne chargent pas le split officiel. Code et smoke test versionnés au commit `c4cbd5e`. Derniers contrôles locaux : 15 tests réussis, Ruff sans erreur.

| Graine | Rendement DQN | Excès vs marché | Changements d'action | Comptages (indices 0, 1, 2, 3, 4) |
|---|---:|---:|---:|---|
| 42 | -4,94 % | -3,40 pts | 405 | 0, 527, 213, 3, 0 |
| 43 | +1,53 % | +3,07 pts | 1 | 743, 0, 0, 0, 0 |
| 44 | -1,55 % | -0,01 pt | 1 | 0, 0, 0, 743, 0 |

Moyenne DQN : -1,6533 %, écart-type échantillonnal (n-1) : 3,2362 points ; excès moyen : -0,1133 point. Marché : -1,54 % ; Buy & Hold : -1,55 % ; Cash : 0 % ; Random moyen : -13,4133 %. Chaque validation rejoue les mêmes 743 transitions (744 bougies) ; aucune fin anticipée. Les graines ne constituent pas des périodes de marché indépendantes. B0 est meilleur que Random mais ne dépasse ni Cash ni le marché en moyenne. Les graines 43 et 44 donnent des politiques constantes opposées ; la graine 42 change souvent d'action. La faible MSE n'établit pas la qualité de la stratégie. Une surestimation de Q ou un effet des coûts reste une hypothèse, pas une cause démontrée.

Les trois exécutions locales du 27 novembre ont terminé 80 000 interactions chacune, 19 751 mises à jour et 79 synchronisations du réseau cible. Neuf épisodes complets de 8 015 pas et un épisode partiel de 7 865 pas par graine. Les neuf fichiers de résultats B0 (configurations, historiques et validations des trois graines) ont été publiés sur main au commit `422284b`. Leur contenu a été vérifié sur GitHub : paramètres identiques hors graine, 80 000 interactions et 19 751 mises à jour par exécution, rendements et comptages d'actions conformes aux résultats ci-dessus. Les poids restent locaux et peuvent être régénérés avec les commandes d'entraînement. Le smoke test est déjà versionné au commit `c4cbd5e`. Aucune mesure de performance sur le test officiel.

### 6.2. Expérience E1 — Double DQN (27 novembre 2026)

La cible Double DQN est calculée en sélectionnant l'action suivante avec le réseau principal, puis en évaluant cette action avec le réseau cible. La seule modification algorithmique est ce calcul ; le reste du protocole B0 est conservé.

| Graine | B0 DQN | E1 Double DQN | Gain (points) | Changements B0 → E1 | Comptages E1 (indices 0 à 4) |
|---|---:|---:|---:|---:|---|
| 42 | -4,94 % | -3,71 % | +1,23 | 405 → 43 | 12, 712, 9, 0, 10 |
| 43 | +1,53 % | +1,53 % | 0,00 | 1 → 1 | 743, 0, 0, 0, 0 |
| 44 | -1,55 % | +7,98 % | +9,53 | 1 → 31 | 688, 2, 1, 11, 41 |
| Moyenne | -1,6533 % | +1,9333 % | +3,5867 | 135,67 → 25 | — |

Écart-type échantillonnal des rendements : 3,2362 → 5,8554 points. Excès moyen sur le marché : -0,1133 → +3,4733 points. Changements d'action moyens : -81,57 %. E1 améliore deux graines et égale la troisième, mais ne réduit pas la dispersion des rendements. Les politiques restent concentrées (Cash pour 42, Short pour 43 et 44). Les résultats ne démontrent ni une réduction effective de la surestimation Q, ni une robustesse sur d'autres régimes de marché. Le nombre de changements d'action ne mesure pas directement les coûts effectifs.

Le code et les 15 fichiers de résultats E1 (12 fichiers des quatre exécutions, trois CSV comparatifs) sont versionnés au commit `1c2e7ce`. Les configurations des trois exécutions complètes correspondent exactement à B0 hors champ `algorithm` ajouté. Chaque graine a réalisé 80 000 interactions, 19 751 mises à jour et 743 transitions de validation sans liquidation. Derniers contrôles locaux : 16/16 tests en 1,97 s, Ruff conforme. Le smoke test E1 (1 200 interactions, 51 mises à jour) donne +1,53 % avec une position short constante. Les résultats et le code publiés ont été contrôlés sur GitHub, sans réexécution indépendante.

**Décision expérimentale proposée :** prendre E1 comme référence intermédiaire, garder B0 comme baseline obligatoire. E2 testera un enrichissement causal par rendements passés à 6, 24 et 168 heures, avec historique de préchauffage et dates inchangées, à paramètres et graines identiques. Ajouter un repère Short constant pour distinguer une politique apprise d'une exposition directionnelle. Ni E1 ni E2 ne sont sélectionnés sur le test officiel.

### 6.3. E2 — Momentum causal (réalisée)

Le 27 novembre 2026, la branche locale `phase-5-momentum` a été créée à partir de la version E1 validée. Les 16 tests de régression ont réussi avant les changements E2. Le script local `src/prepare_momentum.py` a généré les deux jeux enrichis avec succès (journal d'exécution communiqué) :

| Dataset local | Bougies | Colonnes | Période UTC (fin exclue) |
|---|---:|---:|---|
| train_inner_momentum.pkl | 8 016 | 14 | 17/08/2025 – 17/07/2026 |
| validation_momentum.pkl | 744 | 14 | 17/07/2026 – 17/08/2026 |

Trois variables supplémentaires : rendement passé du close à 6, 24 et 168 heures, calculé par P(t)/P(t-h)-1 à partir des bougies disponibles à la décision. Le préchauffage de sept jours permet de conserver les fenêtres initiales ; le script exclut la période officielle avant le calcul. Les fichiers de base restent inchangés. La sélection locale du jeu de variables dans `trading_env.py` et `validation.py` a été ajoutée, ainsi que `ShortAgent` dans `src/agents/baselines.py`.

L'intégration E2 est terminée : argument `--feature-set {base,momentum}`, sélection cohérente en entraînement et validation, ShortAgent et quatre tests supplémentaires. 20 tests réussis en 2,00 s et Ruff conforme d'après le dernier journal local. Code et résultats versionnés au commit `36af89c`. Les trois configurations complètes correspondent à E1 hors champ `feature_set` ajouté ; 80 000 interactions, 19 751 mises à jour et 743 transitions de validation pour chaque graine. Le smoke test E2 (1 200 interactions, 51 mises à jour) donne -0,47 %. L'entrée passe de 7 à 10 ; 384 poids supplémentaires dans la première couche. Les données enrichies restent locales et reproductibles.

| Graine | B0 DQN | E1 DDQN | E2 Momentum | E2 vs E1 (points) | E2 changements | Comptages E2 (indices 0 à 4) |
|---|---:|---:|---:|---:|---:|---|
| 42 | -4,94 % | -3,71 % | -4,24 % | -0,53 | 80 | 0, 0, 0, 703, 40 |
| 43 | +1,53 % | +1,53 % | -1,55 % | -3,08 | 1 | 0, 0, 0, 743, 0 |
| 44 | -1,55 % | +7,98 % | +5,60 % | -2,38 | 4 | 656, 0, 86, 1, 0 |
| Moyenne | -1,6533 % | +1,9333 % | -0,0633 % | -1,9967 | 28,33 | — |

E2 : gain de +1,5900 point vs B0, excès moyen +1,4767 point vs marché, écart-type échantillonnal 5,0857 points (E1 : 5,8554). E2 sous-performe E1 pour les trois graines ; la dispersion diminue légèrement mais les politiques restent concentrées. La stratégie Short constante atteint +1,53 % pour les trois graines ; E1 ne la dépasse que de +0,4033 point en moyenne. E2 n'améliore donc pas la référence E1 sur cette validation. Conserver cette expérience négative et ses résultats pour la soutenance. Les trois graines partagent la même fenêtre de marché et ne prouvent pas une généralisation. Les résultats et le code distants ont été inspectés, les tests locaux n'ont pas été réexécutés indépendamment.

### 6.4. E3 — Learning rate (réalisée)

E3 a testé quatre learning rates en gardant les sept observations de base, Double DQN, les graines 42, 43, 44, 80 000 interactions et les autres paramètres d'E1. Le script `src/train.py` expose `--lr` (défaut 1e-4, valeur positive et finie), transmet la configuration effective à l'agent et l'enregistre dans config.json. Quatre smoke tests de 1 200 pas et douze entraînements complets ont réussi. Ruff conforme et 20 tests réussis en 2,01 s selon le dernier journal local. Le script comparatif local a contrôlé les douze configurations et les budgets (19 751 mises à jour par exécution). Les 53 fichiers du commit `127ebee`, le code, les CSV de synthèse et les quatre configurations de la graine 42 ont été contrôlés sur GitHub ; pas de réexécution indépendante.

| Variante | LR | Graine 42 | Graine 43 | Graine 44 | Moyenne | Écart-type (points) | Changements moyens |
|---|---:|---:|---:|---:|---:|---:|---:|
| E3a | 1e-5 | -8,91 % | -5,51 % | -7,28 % | -7,2333 % | 1,7005 | 351 |
| E3b | 5e-5 | -3,11 % | -1,55 % | -7,71 % | -4,1233 % | 3,2026 | 247,33 |
| E1 | 1e-4 | -3,71 % | +1,53 % | +7,98 % | +1,9333 % | 5,8554 | 25 |
| E3c | 5e-4 | -0,78 % | +2,07 % | +1,53 % | +0,9400 % | 1,5138 | 8 |
| E3d | 1e-3 | -1,55 % | +1,53 % | +1,53 % | +0,5033 % | 1,7782 | 1 |

Aucune variante E3 ne dépasse E1 en moyenne. E3c réduit la dispersion entre graines et les changements d'action (mais n'établit pas une réduction du risque financier). E3d adopte une action constante pour chaque graine ; E3a et E3b changent fréquemment d'action. E3c reste sous le repère Short constant (+1,53 %), tandis qu'E1 ne le dépasse que de 0,4033 point. Retenir E1 comme référence principale et E3c comme candidate secondaire. Au total : 21 entraînements complets, 1 680 000 interactions, hors smoke tests. Toutes les expériences partagent la même fenêtre de validation ; éviter de conclure à une généralisation et prévoir des fenêtres internes supplémentaires avant de figer le modèle.

### 6.5. E4 — Architecture neuronale (réalisée)

E4 compare la largeur des deux couches cachées, à observations de base, DDQN, LR 1e-4, graines 42, 43, 44 et budget 80 000 interactions identiques à E1. Le script expose `--hidden-size` (entier positif, défaut 128), transmis à l'agent et enregistré dans config.json. Quatre tests supplémentaires vérifient le nombre de paramètres et les dimensions de sortie. Trois smoke tests de 1 200 interactions et neuf entraînements complets ont réussi. Dernier contrôle local : 24 tests réussis en 2,07 s et Ruff conforme. Les neuf configurations et budgets ont été contrôlés par le script local ; chaque validation couvre 743 transitions. Le commit `409e46e` contient les 42 fichiers attendus ; code, tests, CSV de synthèse et configurations/historiques de la graine 42 contrôlés sur GitHub, sans réexécution indépendante.

| Variante | Largeur | Paramètres | Graine 42 | Graine 43 | Graine 44 | Moyenne | Écart-type (points) | Changements moyens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E4a | 32 | 1 477 | -3,44 % | -14,93 % | -1,58 % | -6,6500 % | 7,2307 | 122 |
| E4b | 64 | 4 997 | -5,01 % | +0,38 % | -1,57 % | -2,0667 % | 2,7291 | 244,67 |
| E1 | 128 | 18 181 | -3,71 % | +1,53 % | +7,98 % | +1,9333 % | 5,8554 | 25 |
| E4c | 256 | 69 125 | -16,06 % | -0,78 % | -2,81 % | -6,5500 % | 8,2982 | 273,67 |

Les écarts moyens E4a/E4b/E4c vs E1 sont respectivement -8,5833, -4,0000 et -8,4833 points. Les trois variantes ont plus de changements d'action en moyenne que E1 et ne dépassent pas B0 en moyenne. Le rôle des frais reste une hypothèse à vérifier par mesure des coûts. Conserver 128 neurones par couche pour la suite, sans conclure à une supériorité générale. E1 reste référence principale et E3c candidate secondaire. Total cumulé : 30 entraînements complets, 2 400 000 interactions hors smoke tests, dix configurations, une seule fenêtre de validation interne.

### 6.6. E5 — Exploration (réalisée)

E5 rend configurables `--epsilon-decay-steps` et `--epsilon-min`, défauts 40 000 et 0,05. Les variantes ne modifient qu'un paramètre d'exploration par rapport à E1 (DDQN base, largeur 128, LR 1e-4, préremplissage 1 000, graines 42, 43, 44). Six tests supplémentaires couvrent le calendrier epsilon et la préservation des défauts. Quatre smoke tests (1 200 interactions) et douze entraînements de 80 000 interactions ont réussi ; le script comparatif a vérifié configurations, 19 751 mises à jour et epsilon final. Les validations couvrent 743 transitions. Dernier journal local : 30 tests réussis en 2,04 s, Ruff conforme. Les 54 chemins du commit `7a38f75`, le code, les tests, les CSV de synthèse et les quatre configurations/historiques de la graine 42 ont été contrôlés sur GitHub, sans réexécution indépendante.

| Variante | Décroissance | Epsilon min | Graine 42 | Graine 43 | Graine 44 | Moyenne | Écart-type (points) | Changements moyens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E1 | 40 000 | 0,05 | -3,71 % | +1,53 % | +7,98 % | +1,9333 % | 5,8554 | 25 |
| E5a | 20 000 | 0,05 | -4,49 % | +1,73 % | -3,88 % | -2,2133 % | 3,4286 | 36,33 |
| E5b | 60 000 | 0,05 | -19,94 % | -1,55 % | -15,14 % | -12,2100 % | 9,5387 | 494 |
| E5c | 40 000 | 0,01 | -9,03 % | -0,78 % | -4,69 % | -4,8333 % | 4,1269 | 35,67 |
| E5d | 40 000 | 0,10 | +4,38 % | -3,25 % | +5,06 % | +2,0633 % | 4,6140 | 53,67 |

E5d devient la meilleure moyenne observée : +0,1300 point vs E1, +3,7167 points vs B0, +3,6033 points vs marché, +0,5333 point vs Short constant. Les gains appariés vs E1 sont +8,09, -4,78 et -2,92 points ; l'amélioration repose donc sur une seule graine et ne suffit pas à établir une supériorité robuste. E5b présente 741 et 740 changements d'action pour les graines 42 et 44. Conserver E1 comme référence contrôlée, E5d comme candidate provisoire en rendement et E3c comme candidate à moindre dispersion entre graines. Cumul : 14 configurations, 42 entraînements complets et 3 360 000 interactions hors smoke tests.

### 6.7. E6 — Fonction de récompense (réalisée)

E6 rend configurable `--turnover-penalty` (défaut 0). À paramètres E1 constants, la récompense d'entraînement est le rendement logarithmique net du portefeuille moins lambda fois la variation absolue des positions cibles successives. La position initiale est nulle à chaque épisode. Les frais simulés et la validation économique restent inchangés. Cette pénalité modifie l'objectif d'apprentissage ; elle ne mesure pas exactement les volumes échangés ni les frais.

Cinq smoke tests (dont un contrôle à lambda nul) et douze entraînements complets à 80 000 interactions ont réussi. Le contrôle de régression compare les quatre agents historiques E1 et vérifie séparément Short, ajouté depuis E2. Il confirme l'identité des résultats du smoke test sans pénalité. Les 37 tests locaux réussissent (2,99 s) et Ruff est conforme. Le script comparatif local vérifie configurations, 19 751 mises à jour, 743 transitions de validation et égalité récompense modifiée = récompense originale − pénalité. Code et 17 exécutions sauvegardés dans `17ef004`, cinq CSV comparatifs publiés dans `0b899d9`. Les 58 chemins modifiés, code, tests, classement, statistiques et sommes de récompenses ont été contrôlés sur GitHub, sans réexécution indépendante.

| Variante | Lambda | Graine 42 | Graine 43 | Graine 44 | Moyenne | Écart-type (points) | Changements moyens |
|---|---:|---:|---:|---:|---:|---:|---:|
| E1 | 0 | -3,71 % | +1,53 % | +7,98 % | +1,9333 % | 5,8554 | 25 |
| E6a | 0,0001 | -3,10 % | -2,57 % | +0,84 % | -1,6100 % | 2,1382 | 14,67 |
| E6b | 0,0005 | +0,08 % | -5,79 % | +1,53 % | -1,3933 % | 3,8760 | 15,33 |
| E6c | 0,001 | -3,51 % | -0,17 % | -1,55 % | -1,7433 % | 1,6784 | 4,33 |
| E6d | 0,005 | 0 % | 0 % | -0,93 % | -0,3100 % | 0,5369 | 0,33 |

E6 réduit les changements d'action moyens pour chaque variante mais aucune ne dépasse E1 en rendement moyen. E6d (deux graines en Cash constant, une presque toujours Long) illustre une pénalisation excessive : la dispersion entre graines diminue, sans démontrer une amélioration du risque ou du rendement économique. Les pénalités cumulées d'E6d atteignent 156,0275 à 171,3375 sur 80 000 interactions, contre 5,2824 à 5,4328 pour E6a ; ces sommes ne sont pas des pertes financières. Conserver lambda = 0. E5d reste meilleure moyenne provisoire (+2,0633 %), E1 référence contrôlée, E3c candidate à moindre dispersion. Cumul : 18 configurations, 54 entraînements complets, 4 320 000 interactions hors smoke tests.

### 6.8. E7 — Combinaison (réalisée)

E7 combine le LR 0,0005 d'E3c et l'epsilon minimal 0,10 d'E5d, avec DDQN base, largeur 128, décroissance 40 000, lambda nul et autres paramètres E1 inchangés. Aucune modification du code n'a été nécessaire. Un smoke test et trois entraînements complets (80 000 interactions par graine) ont réussi. Dernier contrôle local : 37 tests réussis en 2,10 s, Ruff conforme. Le commit `5a1e969` publie 17 nouveaux fichiers. Les chemins, les trois configurations complètes, leurs dernières lignes d'entraînement (80 000 interactions, 19 751 mises à jour, epsilon final 0,10, pénalité nulle), les résultats DDQN et les CSV de classement, statistiques et interaction ont été contrôlés sur GitHub, sans réexécution indépendante.

| Variante | LR | Epsilon min | Graine 42 | Graine 43 | Graine 44 | Moyenne | Écart-type (points) | Changements moyens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E1 | 0,0001 | 0,05 | -3,71 % | +1,53 % | +7,98 % | +1,9333 % | 5,8554 | 25 |
| E3c | 0,0005 | 0,05 | -0,78 % | +2,07 % | +1,53 % | +0,9400 % | 1,5138 | 8 |
| E5d | 0,0001 | 0,10 | +4,38 % | -3,25 % | +5,06 % | +2,0633 % | 4,6140 | 53,67 |
| E7 | 0,0005 | 0,10 | 0 % | +1,53 % | -3,11 % | -0,5267 % | 2,3644 | 0,67 |

E7 est inférieur de 2,4600 points à E1 et de 2,5900 points à E5d. Les trois politiques observées en validation sont constantes sur 743 transitions : Cash (42), Short (43), Long avec exposition 200 % (44). Le contraste d'interaction E7 − E3c − E5d + E1 vaut -7,31, +4,24 et -1,72 points par graine, soit -1,5967 point en moyenne. Il ne suggère pas de synergie moyenne sur cette fenêtre, sans permettre de conclusion statistique générale. E7 n'est pas retenue comme meilleure configuration. E5d conserve la meilleure moyenne provisoire ; E1 est la référence DDQN et E3c la candidate à moindre dispersion entre ces trois configurations. Cumul : 19 configurations, 57 entraînements complets, 4 560 000 interactions hors smoke tests.

### Validation chronologique de robustesse — phase 5B (validée et publiée)

Les trois fenêtres supplémentaires ont été implémentées avec `--window V1/V2/V3/V4`, V4 restant la fenêtre par défaut. Les scripts `src/trading_env.py`, `src/train.py`, `src/validation.py` ont été adaptés ; `tests/test_windows.py` ajoute sept tests. Toutes les dates de fin sont exclusives, en UTC. L'entraînement commence le 17 août 2025. Les nouvelles fenêtres utilisent uniquement les variables de base de `train.pkl` (pas de données de l'évaluation officielle).

| Fenêtre | Validation (2026) | Observations entraînement | Observations validation | Transitions validation |
|---|---|---:|---:|---:|
| V1 | 17 avril – 17 mai | 5 832 | 720 | 719 |
| V2 | 17 mai – 17 juin | 6 552 | 744 | 743 |
| V3 | 17 juin – 17 juillet | 7 296 | 720 | 719 |
| V4 | 17 juillet – 17 août | 8 016 | 744 | 743 |

Journal local du 28 novembre : Ruff conforme, 44 tests réussis (dernier contrôle : 2,09 s), contrôle de régression V4 réussi (configuration identique hors champ window, CSV d'entraînement et validation identiques), 4 smoke tests et 45 entraînements supplémentaires réussis. Pour B0, E1, E3c, E5d, E7, trois graines (42, 43, 44), 80 000 interactions et 19 751 mises à jour par entraînement. Aucun arrêt anticipé en validation dans les 45 nouveaux essais. Cumul : 102 entraînements complets, 8 160 000 interactions hors smoke tests, dont 45 nouveaux essais de robustesse. Le script `src/analyze_robustness.py` contrôle les 49 nouvelles exécutions, les 15 résultats historiques V4 et déduplique les références. Il produit 60 évaluations apprenantes et 48 références (108 lignes). Contrôle local `ROBUSTNESS COMPARISON OK` réussi. Code, tests, CSV publiés dans `1a8b29c` (156 chemins, 153 nouveaux fichiers). Sur GitHub, les 108 lignes agrégées, leurs horizons, leurs comptes d'actions et les statistiques des deux tables de synthèse ont été vérifiés et recalculés indépendamment ; les entraînements n'ont pas été réexécutés à distance.

| Configuration | V1 (%) | V2 (%) | V3 (%) | V4 (%) | Moyenne (%) | Écart-type (pts, n=12) | Pire essai (%) | Excès moyen (pts) | Essais positifs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B0 | -8,2167 | -24,6367 | -10,5633 | -1,6533 | -11,2675 | 12,7268 | -34,82 | -7,3025 | 2/12 |
| E1 | +1,1500 | -6,7333 | -6,8400 | +1,9333 | -2,6225 | 12,6204 | -32,73 | +1,3425 | 5/12 |
| E3c | +4,9733 | -16,2333 | -0,5300 | +0,9400 | -2,7125 | 11,1488 | -32,95 | +1,2525 | 6/12 |
| E5d | +0,4633 | -3,9967 | +2,6067 | +2,0633 | +0,2842 | 9,7478 | -23,00 | +4,2492 | 7/12 |
| E7 | +4,9733 | -22,0767 | -0,9533 | -0,5267 | -4,6458 | 13,2704 | -32,94 | -0,6808 | 4/12 |

| Référence non apprenante | V1 (%) | V2 (%) | V3 (%) | V4 (%) | Moyenne (%) |
|---|---:|---:|---:|---:|---:|
| Marché | +4,27 | -15,74 | -2,85 | -1,54 | -3,9650 |
| Buy & Hold | +4,26 | -15,75 | -2,86 | -1,55 | -3,9750 |
| Cash | 0 | 0 | 0 | 0 | 0 |
| Short | -4,28 | +15,73 | +2,84 | +1,53 | +3,9550 |
| Random | +4,3500 | -12,2633 | -9,9200 | -13,4133 | -7,8117 |

Chaque fenêtre a un poids identique ; chaque configuration a trois graines par fenêtre. Les moyennes sont arithmétiques, non des rendements composés. Les références sont dédupliquées par fenêtre et graine (V4 : CSV E7). E5d est la meilleure candidate apprenante parmi les cinq testées : rendement moyen positif, meilleur pire essai et plus faible dispersion globale. Cependant Short dépasse E5d de 3,6708 points en moyenne dans ces périodes majoritairement baissières, et E5d peut perdre 23 %. Les résultats ne démontrent donc pas une supériorité générale du RL, ni une mesure de volatilité du portefeuille. La dispersion porte sur les résultats des essais, pas sur la série de rendements horaires. Les trois fenêtres nouvelles appartenaient aux données d'entraînement des expériences antérieures : la validation rétrospective n'est pas indépendante de la sélection d'hyperparamètres.

**Phase 6 réalisée.** E5d, graine historique 42, a été figée et réentraînée avant le test officiel. Les résultats et les preuves sont détaillés dans le bilan de phase 6 ci-dessous.

### 6.9. Bilan et décision avant la phase 6

Les phases 1 à 5 sont intégrées au commit `d759948`. 19 configurations B0–E7, 102 entraînements complets, 8 160 000 interactions hors smoke tests, 44 tests locaux et 108 évaluations de robustesse agrégées. Les analyses, essais négatifs, incidents et correctifs sont récapitulés dans [README.md](README.md) et [AVANCEMENT.md](AVANCEMENT.md). Le choix E5d repose sur la moyenne de quatre fenêtres parmi cinq configurations apprenantes, non sur la performance officielle. Short dépasse E5d de 3,6708 points en moyenne ; aucune supériorité générale n'est établie. Proposition de retenir la graine historique 42 (et non la meilleure graine interne 43), 80 000 interactions, données d'entraînement complètes, aucune pénalité additionnelle. La graine et les modalités exactes d'évaluation doivent être figées avant toute mesure officielle. Les tests d'intégrité de la période officielle ne constituent pas une évaluation de performance.

### Phase 6 — Modèle figé et évaluation officielle (28 novembre 2026)

**Choix avant le test.** E5d (Double DQN, 7 → 128 → 128 → 5, 18 181 paramètres, ReLU, Adam, MSE, LR 0,0001, gamma 0,99, batch 64, replay 50 000, cible synchronisée toutes les 250 mises à jour, epsilon initial 1, minimum 0,10, décroissance 40 000 après 1 000 interactions, apprentissage toutes les 4 interactions, aucune pénalité additionnelle). Graine historique 42 choisie sans sélectionner la meilleure graine interne 43. Protocole publié avant la mesure officielle (`de8de2b`).

**Réentraînement final (6A–6B).** Réutilisation de la boucle d'apprentissage sur les 8 760 bougies autorisées, du 17 août 2025 au 17 août 2026 exclu. Smoke de 1 200 interactions, 51 mises à jour, 48 tests locaux réussis. Entraînement complet : 80 000 interactions, 19 751 mises à jour, 15,23 secondes dans le journal local, neuf épisodes complets de 8 759 transitions et un épisode partiel de 1 169 transitions, aucune terminaison anticipée, epsilon final 0,10. La récompense cumulée des épisodes complets passe de -1,311799 à -0,560923 avec des fluctuations ; la MSE moyenne passe de 0,000384640 à 0,000035811. Le dixième épisode, plus court, n'est pas comparable. Ni la perte ni la récompense d'apprentissage avec exploration ne démontrent une rentabilité hors échantillon. Cumul du projet : 103 entraînements complets (102 expérimentaux + 1 final), 8 240 000 interactions hors smoke tests.

Le modèle final, sa [configuration](results/final/config.json), son [historique](results/final/training.csv), ses [poids](results/final/dqn.pt) et son [empreinte](results/final/model_sha256.txt) sont publiés au commit `cb1f788`. Taille : 75 429 octets ; paramètres finis et chargement strict validés localement. SHA256 : `a83a1791aa4244b8d1bbe291243dc65f24bf48e8e655af643559ad5e12cec3a6`.

**Préparation de l'évaluateur (6C).** Extraction de `evaluate_agent` du notebook dans `src/teacher_evaluator.py`. Deux variables locales inutilisées `info` renommées `_info` (Ruff RUF059) ; comparaison AST au notebook après annulation des renommages réussie. Le test limité à 20 transitions échouait car TradingEnv n'avait pas encore construit `results_metrics` ; le test a été corrigé pour utiliser deux épisodes complets, sans changer le calcul des rendements ni le protocole officiel. Ruff conforme, 52/52 tests locaux en 2,19 s. Les quatre fichiers de la phase 6C sont publiés au commit `61e0657` avant le lancement officiel.

**Contrôle technique V4.** Dix épisodes complets (743 pas chacun), rendement moyen -14,053 %, marché -1,54 %, excès -12,513 points, pire -15,30 %, meilleur -13,91 %, 0/10 positifs. Aucun changement des poids. [CSV de contrôle](results/final/evaluation_smoke.csv). V4 appartient désormais aux données du réentraînement : il s'agit d'un diagnostic in-sample, pas d'une validation indépendante. La graine 42 et les poids ont été conservés malgré cette dégradation.

**Protocole officiel (6D).** Du 17 août au 17 septembre 2026 exclu, 744 observations horaires, positions [-1, 0, 0.5, 1, 2], frais de transaction 0,01 %, intérêt d'emprunt 0,0003 % par heure. Position initiale aléatoire comme dans le notebook, contrairement à Cash fixe pendant les expériences internes. Graine d'évaluation 42 fixée avant le test ; politique greedy, 10 épisodes sans plafond de pas, aucun apprentissage. `env.unwrapped` expose la méthode `get_metrics` attendue par le notebook. Pas de modification de la fonction de calcul des métriques. Le script vérifie la configuration, l'empreinte, les poids inchangés, les colonnes, les valeurs finies et l'excès de rendement, et refuse d'écraser un CSV existant.

#### Résultats officiels obtenus et publiés

| Épisode | Portefeuille (%) | Marché (%) | Excès (points) | Transitions |
|---:|---:|---:|---:|---:|
| 1 | +9,09 | +21,12 | -12,03 | 743 |
| 2 | +9,08 | +21,12 | -12,04 | 743 |
| 3 | +9,10 | +21,12 | -12,02 | 743 |
| 4 | +9,08 | +21,12 | -12,04 | 743 |
| 5 | +9,08 | +21,12 | -12,04 | 743 |
| 6 | +7,46 | +21,12 | -13,66 | 743 |
| 7 | +9,10 | +21,12 | -12,02 | 743 |
| 8 | +9,10 | +21,12 | -12,02 | 743 |
| 9 | +9,10 | +21,12 | -12,02 | 743 |
| 10 | +9,08 | +21,12 | -12,04 | 743 |
| Moyenne | +8,927 | +21,120 | -12,193 | 743 |

Statistiques recalculées indépendamment à partir des dix lignes du [CSV officiel publié](eval/evaluation_results.csv) : médiane +9,085 %, écart-type échantillonnal 0,515537 point, min +7,46 %, max +9,10 %, 10/10 positifs, 0/10 au-dessus du marché, 7 430 transitions, aucun épisode écourté, récompense cumulée moyenne 0,085520. Les six colonnes et dix lignes correspondent exactement au journal local. CSV publié au commit `eb7836f` ; 551 octets en local (CRLF), 540 octets dans Git (LF), même contenu après normalisation. SHA256 du CSV local Windows : `1b7dc4a64b162ec235923330f982de6dee62fcb9ea4c2fbff6ab90edbdb4d17e` (dépend des fins de ligne). L'empreinte SHA256 du modèle a été contrôlée localement après évaluation ; le blob Git des poids est inchangé depuis `cb1f788` (75 429 octets). Le dernier contrôle local valide 52 tests en 2,17 s et Ruff sans erreur. Les résultats ont été vérifiés à partir des CSV et des journaux, sans réexécuter l'évaluation à distance.

**Conclusion.** Sur les quatre fenêtres internes, E5d améliore B0 de 11,5517 points et le marché de 4,2492 points en moyenne, mais reste en retrait de Short. Le réentraînement complet ne reproduit pas la performance de V4, et le test officiel est positif en absolu mais sous-performe le marché de 12,193 points. Les conditions d'entraînement et d'initialisation diffèrent : ces comparaisons ne sont pas toutes contrôlées. Les dix épisodes officiels rejouent les mêmes prix ; leur dispersion n'est pas une estimation de risque horaire ni une preuve de généralisation. La politique exacte et ses causes de sous-performance ne sont pas établies par les seuls six champs du CSV. Aucun résultat officiel comparable de B0 n'a été mesuré ; ne pas attribuer à l'optimisation une amélioration démontrée sur le test officiel. Conserver les résultats sans ajuster le modèle après le test.

**Reproduction.** Avec les données préparées et les dépendances verrouillées, `uv run python -m pytest -q` et `uv run ruff check src tests` vérifient le code. `uv run python -m src.evaluate_final --official` permet de reproduire le protocole avec les poids publiés, dans un environnement de reproduction distinct où le CSV de destination n'existe pas. Ne pas supprimer ou écraser le livrable original. `uv run python -m src.train_final` reproduit la procédure d'entraînement dans un espace sans exécution existante, sans garantie d'identité binaire sur une autre plateforme. Le modèle officiel est celui dont l'empreinte figure ci-dessus.

## 7. Évaluation finale et reproductibilité

Le notebook fournit `evaluate_agent` et illustre son usage avec `RandomAgent`. Passer **l’agent final entraîné** et `env_eval` à cette fonction. `choose_action_eval(state)` doit renvoyer un indice valide sans mettre à jour les poids. L’exemple utilise **10 épisodes**, avec `max_steps=None` pour parcourir la période disponible. Ces épisodes rejouent la même fenêtre de prix. Plusieurs graines d’entraînement renseignent sur une autre source de variabilité.

| Colonne du CSV, dans l’ordre fourni | Lecture |
|---|---|
| `episode` | Numéro de l’épisode, à partir de 1 |
| `portfolio_return` | Rendement du portefeuille, sous forme décimale |
| `market_return` | Rendement du marché sur la trajectoire évaluée, sous forme décimale |
| `excess_return` | `portfolio_return - market_return`. Une valeur de 0,025 correspond à un écart de 2,5 points de pourcentage. |
| `steps` | Nombre de pas effectivement joués, à examiner en cas de fin anticipée |
| `total_reward` | Somme des récompenses de l’épisode |

**Emplacement du CSV.** L’exemple écrit dans `eval_folder / "evaluation_results.csv"`. Pour détecter un sous-dossier `Project/`, sa cellule de préparation recherche spécifiquement `Project/Project_Instruction.ipynb`. Avec le seul fichier fourni nommé `Project_Instruction_New_Class.ipynb`, les dossiers `data/` et `eval/` sont donc créés dans le répertoire de travail du noyau. Vérifier le chemin affiché lors de l’export.

Le notebook utilise **Python 3.12**. Il fixe `gym-trading-env==0.3.5`, `gymnasium==1.2.1`, `numpy==2.2.6`, `pandas==2.3.3`, `matplotlib==3.10.7`, `certifi==2025.10.5` et `pyecharts==2.0.9`. Les corrigés neuronaux utilisent PyTorch. Relever sa version effective dans l’environnement d’entraînement choisi. Le rendu visuel est facultatif.

Pour reprendre une expérience, conserver les dates des découpages, les paramètres, les graines, les poids du modèle évalué et la commande utilisée. Comme dans les modèles de suivi, les futurs scripts longs peuvent afficher les phases de téléchargement, d’entraînement et d’évaluation avec `print(..., flush=True)`. Le journal d’expérience et l’état des livrables se trouvent dans [AVANCEMENT.md](./AVANCEMENT.md).

**Références techniques du notebook** — [Gym Trading Env](https://gym-trading-env.readthedocs.io/en/latest/) · Bougies horaires via `GET /api/v3/klines`. [Binance Spot Market, section « Kline/Candlestick data »](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market)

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
### Decisions scientifiques

- Conserver Last apres 80 000 interactions comme reference.
- Retenir E13j comme candidat exploratoire.
- Ne pas selectionner une graine sur son seul rendement.
- Reporter E13k tant que les donnees supplementaires
  ne sont pas explicitement autorisees.
- Ne pas utiliser le jeu officiel pour optimiser les agents.
- Confirmer les configurations sur davantage de graines.

Les quatre fenetres internes ont deja ete utilisees
pour plusieurs selections de configurations.
Elles ne constituent donc pas un nouveau holdout independant.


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
