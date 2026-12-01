# E17 · Effet d’une tête Dueling sur le DDQN E10d

**Sur les douze paires prévues, Dueling perd en moyenne 6,647 points de rendement net face à E10d.** Le gain est négatif dans chacune des quatre fenêtres et pour chacune des trois graines en moyenne. La seule paire favorable, V4 avec la graine 43, gagne 0,334 point alors que les deux agents perdent de l’argent. E10d reste la référence pour cette configuration à sept actions.

## Comparaison financière

Chaque épisode démarre en cash avec 1 000 USDT. Les deux agents prennent leurs décisions gloutonnes sur les mêmes observations horaires. À budget et hyperparamètres fixes, la tête Dueling ajoute 129 paramètres au réseau de 18 439 paramètres. L’écart mesure Dueling moins E10d au sein d’une paire. La médiane et l’écart-type des écarts sont calculés sur les douze différences individuelles. [Protocole antérieur à la campagne](protocole-e17.md).

| Mesure | Dueling | E10d | Écart apparié |
|---|---:|---:|---:|
| Rendement net moyen (%) | −5,337 | +1,310 | −6,647 pt |
| Rendement net médian (%) | −4,275 | +1,209 | −5,999 pt |
| Écart-type des rendements (pt, n−1) | 6,032 | 3,711 | 6,271 |
| Rendement minimum (%) | −18,503 | −6,482 | −18,372 pt |
| Rendement maximum (%) | +1,157 | +9,738 | +0,334 pt |
| Drawdown maximal moyen (%) | 8,796 | 6,315 | +2,482 pt |
| Commissions moyennes (USDT) | 20,556 | 6,449 | +14,107 |
| Effet moyen des intérêts (USDT, signé) | −0,0402 | −0,0014 | −0,0388 |
| Turnover moyen (fois la valeur courante échangée) | 212,988 | 62,927 | +150,062 |
| P&L moyen de détention (USDT) | −32,775 | +19,553 | −52,328 |
| P&L net moyen (USDT) | −53,371 | +13,103 | −66,474 |

Le résultat net se réconcilie en additionnant P&L de détention et effet signé des intérêts, puis en soustrayant les commissions. Sur les 66,474 USDT perdus en moyenne face au témoin, 52,328 proviennent de la détention (78,7 %), 14,107 des commissions et 0,039 des intérêts. Les coûts sont concentrés : en V1, graine 44, Dueling paie 119,268 USDT de commissions de plus et échange 1 206,953 fois la valeur courante de plus que le témoin. En V2, les commissions supplémentaires ne sont que de 3,470 USDT en moyenne et l’écart de détention atteint −113,149 USDT. Ces chiffres identifient les composantes comptables du déficit ; ils ne permettent pas d’attribuer à un mécanisme d’apprentissage particulier le choix des positions. [Statistiques complètes](../results/e17_dueling/diagnostics/statistiques.csv) · [Graphique de l’attribution par fenêtre](../results/e17_dueling/diagnostics/attribution_par_fenetre.png).

## Douze comparaisons appariées

| Fenêtre | Graine | Dueling (%) | E10d (%) | Gain net (pt) |
|---|---:|---:|---:|---:|
| V1 | 42 | −4,122 | +2,564 | −6,686 |
| V1 | 43 | −4,427 | +0,885 | −5,312 |
| V1 | 44 | −7,684 | +2,753 | −10,437 |
| V2 | 42 | −4,687 | +2,982 | −7,669 |
| V2 | 43 | −18,503 | −6,482 | −12,021 |
| V2 | 44 | −5,557 | +9,738 | −15,295 |
| V3 | 42 | −15,537 | +2,835 | −18,372 |
| V3 | 43 | −2,459 | −0,476 | −1,983 |
| V3 | 44 | −1,457 | −0,241 | −1,216 |
| V4 | 42 | −0,325 | +0,409 | −0,734 |
| V4 | 43 | −0,443 | −0,777 | +0,334 |
| V4 | 44 | +1,157 | +1,533 | −0,376 |

Le rendement absolu le plus faible se produit en V2, graine 43. Le désavantage **relatif** le plus important se produit en V3, graine 42. En V4, Dueling réduit légèrement le drawdown et les commissions tout en cédant encore 0,259 point de rendement moyen. [Carte des douze gains](../results/e17_dueling/diagnostics/gains_apparies.png) · [Fichier apparié des deux portefeuilles](../results/e17_dueling/diagnostics/finances_appariees.csv).

| Bloc | Gain net (pt) | Δ drawdown (pt) | Δ commissions (USDT) | Δ effet intérêts (USDT) | Δ turnover |
|---|---:|---:|---:|---:|---:|
| V1 | −7,478 | +2,769 | +38,917 | −0,0832 | +397,308 |
| V2 | −11,662 | +2,419 | +3,470 | +0,0018 | +50,337 |
| V3 | −7,191 | +4,792 | +15,765 | −0,0569 | +169,266 |
| V4 | −0,259 | −0,053 | −1,723 | −0,0169 | −16,665 |
| Graine 42 | −8,365 | +2,285 | +8,533 | −0,0995 | +94,574 |
| Graine 43 | −4,746 | +4,925 | +0,805 | −0,0132 | +15,132 |
| Graine 44 | −6,831 | +0,236 | +32,983 | −0,0037 | +340,479 |

Chaque ligne « fenêtre » moyenne trois graines, chaque ligne « graine » quatre fenêtres. E17 fournit une comparaison exploratoire sur des marchés déjà utilisés dans le développement. Trois initialisations limitent l’inférence à d’autres entraînements. Le résultat ne justifie pas de promouvoir Dueling dans cette configuration. [Finances par fenêtre](../results/e17_dueling/diagnostics/finances_par_window.csv) · [Finances par graine](../results/e17_dueling/diagnostics/finances_par_seed.csv).

## Exécution et audit

La campagne a été exécutée par le propriétaire dans PowerShell le 1er décembre 2026 de 21 h 57 min 41 s à 22 h 01 min 46 s, heure de Paris, en 245,1047 s de temps mural. Les douze cellules totalisent 242,705 s enregistrées. Branche de départ `phase-17-dueling`, commit `06ca018ea80ca12b34558d241905bcc0c109d587`. Chaque historique atteint 80 000 interactions et 19 751 mises à jour, soit 960 000 interactions et 237 012 mises à jour.

La clôture contrôle les identifiants, les six entrées sources de chaque manifeste, les quatre fichiers par cellule, les 12 poids Dueling distincts, les 12 poids témoins historiques et la configuration attendue de chaque cellule. Le rechargement strict des poids et le rejeu de validation ont reproduit les bilans et les quatre tableaux du runner. Les deux bras comptent chacun 8 772 transitions, zéro faillite et un résidu comptable horaire maximal de 0 USDT. Contrôles historiques réussis sur les six artefacts du gel `10ce550`, les 63 entrées du manifeste E14 et les résultats E14/E15/E16/E14bis. [Audit machine](../results/e17_dueling/diagnostics/audit.json).

Avec les poids locaux, `uv run python -m studies.close_dueling_e17 --output <nouveau-dossier>` reproduit le diagnostic et les figures en lecture des cellules existantes. La liste de publication conserve les manifestes et exclut les poids. [Inventaire v2.24](publication-v2.24.txt).
