# Integration AirROI, DuckDB et agent intelligent

## Objectif

Connecter l'experimentation ML/DL au planificateur
intelligent de voyage, sans modifier sa logique
d'optimisation budgetaire.

## Architecture

Le Data Warehouse contient deux schemas :

- main : 13 tables originales.
- forecast : 5 nouvelles tables analytiques.

Tables ajoutees :

| Table | Lignes pour le run de reference |
|---|---:|
| forecast.model_run | 1 |
| forecast.city_month_history | 36 |
| forecast.validation_metrics | 5 |
| forecast.test_city_metrics | 3 |
| forecast.city_month_evaluation | 6 |
| Total | 51 |

Les tables analytiques sont reliees a dim_city
par city_id.

Aucune donnee individuelle AirROI n'est chargee
dans ces nouvelles tables.

## Integration ETL

Le script load_airroi_analytics.py effectue un
chargement transactionnel avec :

- Verification de la sauvegarde SHA-256.
- Revalidation des donnees et des resultats.
- Comparaison du contenu des 13 tables originales.
- Chargement des statistiques agregees.
- Annulation de la transaction en cas d'erreur.
- Remplacement controle du meme run sans doublons.

## Integration de l'agent

Le module forecast_tools.py interroge DuckDB
en lecture seule.

Le module planning_service.py combine :

- AgentResult : resultat valide de l'agent original.
- price_context : contexte analytique AirROI.

L'agent continue de calculer son budget avec
les sources tarifaires existantes.

Le contexte AirROI n'ecrase aucun prix et ne
modifie pas le budget.

## Scenarios valides

Duree : 5 jours.
Budget demande : 800 EUR.

| Ville | Cout initial | Cout final | Economie |
|---|---:|---:|---:|
| Rome | 1125.08 | 795.24 | 329.84 |
| Florence | 961.16 | 583.16 | 378.00 |
| Milan | 1090.76 | 586.44 | 504.32 |

Les prix des vols sont simules.

Les plans ne constituent pas des reservations
confirmees.

## Inference experimentale

Run de reference : 20261224_100024_883095.

Modele selectionne : Baseline Persistence.

Dernier mois observe : octobre 2026.
Mois cible : novembre 2026.

Nombre d'hebergements eligibles : 296.

L'inference recharge le modele local et utilise
les trois derniers mois observes, sans reentrainement.

La projection n'est pas evaluee, car les valeurs
reelles du mois cible ne sont pas disponibles
dans le dataset actuel.

Elle ne constitue pas une prevision future
operationnelle a la date de l'experimentation.

## Validation

- 74 tests unitaires ML/DL reussis.
- 67 tests unitaires de l'agent reussis.
- 29 controles de preparation AirROI reussis.
- 30 controles des resultats AirROI reussis.
- 19 controles du schema forecast reussis.
- 18 controles qualite du schema original reussis.
- 3 scenarios de planification enrichie reussis.
- 13 tables originales preservees.
- Inference experimentale reussie.

## Demonstration

    python -m scripts.run_agent_enriched Rome 5 800
    python -m scripts.run_agent_enriched Florence 5 800
    python -m scripts.run_agent_enriched Milan 5 800

    python -m ml.predict_airroi --run-id 20261224_100024_883095

## Limites

Les donnees AirROI sont limitees a douze mois.

Le modele est valide experimentalement pour
un horizon d'un mois avec des prix observes.

Les donnees doivent etre actualisees avant
toute utilisation predictive pour des dates futures.

L'utilisation reste academique et non commerciale.

Source : AirROI, https://www.airroi.com/data-portal
