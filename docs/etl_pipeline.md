# Pipeline ETL - Italy Travel Agent

## 1. Objectif

Le pipeline ETL collecte, transforme, valide et charge les
donnees touristiques de Rome, Florence et Milan dans DuckDB.

Son orchestration est assuree par Prefect.

## 2. Technologies

- Python 3.13.16
- DuckDB 2.0.1
- Prefect 3.9.6
- Pandas
- Requests
- Holidays
- OpenStreetMap / Overpass
- Open-Meteo
- Inside Airbnb
- GTFS

## 3. Architecture du pipeline

```mermaid
flowchart TD
    A[Extraction Airbnb et GTFS] --> B[Validation des fichiers bruts]
    B --> C{Fichiers valides ?}
    C -->|Non| D[Arret du pipeline]
    C -->|Oui| E[Transformation et chargement]
    E --> F[(Data Warehouse DuckDB)]
    F --> G[Controle du dictionnaire]
    G --> H[Controle integrite]
    H --> I[Controle qualite]
    I --> J{Validation reussie ?}
    J -->|Oui| K[Completed]
    J -->|Non| L[Failed]
```

## 4. Taches orchestrees

| Ordre | Script | Fonction |
|---|---|---|
| 1 | download_airbnb.py | Extraction Airbnb |
| 2 | download_gtfs.py | Extraction GTFS |
| 3 | check_raw_files.py | Validation des archives |
| 4 | load_airbnb.py | Nettoyage des hebergements |
| 5 | load_date.py | Dimension temporelle |
| 6 | load_poi.py | Points d'interet OpenStreetMap |
| 7 | load_transit.py | Estimation des temps de trajet |
| 8 | load_flights.py | Generation des prix de vols simules |
| 9 | load_activity_prices.py | Activites et taxes touristiques |
| 10 | load_weather.py | Donnees meteorologiques |
| 11 | check_dictionary.py | Conformite du dictionnaire |
| 12 | check_warehouse.py | Integrite du warehouse |
| 13 | check_data_quality.py | Validation des donnees |

## 5. Resultats du Data Warehouse

Resultats observes le 6 decembre 2026 :

| Table | Nombre de lignes |
|---|---:|
| dim_city | 3 |
| dim_date | 730 |
| dim_neighbourhood | 107 |
| dim_poi | 11993 |
| dim_source | 6 |
| fact_activity_price | 90 |
| fact_agent_iteration | 10 |
| fact_agent_run | 5 |
| fact_flight_price | 672 |
| fact_listing_price | 66690 |
| fact_tourist_tax | 4 |
| fact_transit_time | 983 |
| fact_weather | 1143 |
| TOTAL | 82436 |

## 6. Qualite et securite

- 15 fichiers bruts valides sur 15.
- 18 controles qualite reussis sur 18.
- 13 tables comparees au dictionnaire sans ecart.
- 53 tests unitaires de l'agent reussis.
- Verification de l'integrite des relations.
- Verification des identifiants selectionnes.
- Verification SHA-256 des fichiers bruts Airbnb et GTFS.
- Chargements Airbnb et meteo proteges par transaction.
- Protection de la base originale pendant les tests.

## 7. Test volontaire d'echec

Execution Prefect : iron-ibis.

Une archive GTFS invalide a ete introduite dans
l'environnement de test.

Resultats :

- 14 fichiers valides.
- 1 fichier invalide detecte.
- Arret du workflow apres trois taches.
- Les dix taches suivantes ne sont pas executees.
- Archive originale restauree.
- Base de test intacte.
- Base originale intacte.

Le statut Failed correspond au comportement attendu.

## 8. Test de reproductibilite

Execution Prefect : miniature-mastodon.

Les tables avant et apres execution ont ete comparees
avec EXCEPT ALL dans DuckDB.

Resultats :

- 13 comparaisons reussies.
- 0 comparaison echouee.
- 82388 lignes identiques sur le perimetre compare.

Les 48 previsions meteorologiques dynamiques et le champ
downloaded_on de dim_source sont exclus de la comparaison.

## 9. Tracabilite

Les manifestes Airbnb et GTFS contiennent :

- URL de provenance.
- Date historique de telechargement.
- Fiabilite de la date.
- Date de verification.
- Statut du fichier.
- Taille en octets.
- Empreinte SHA-256.

Les dates historiques sont conservees lors de la
reutilisation des fichiers locaux.

## 10. Lancement de Prefect

Terminal 1 :

    prefect server start

Terminal 2 :

    prefect config set PREFECT_API_URL="http://127.0.0.1:4200/api"

Execution manuelle avec un environnement de test prepare :

    python scripts/prefect_etl.py CHEMIN_WORKSPACE

Deploiement :

    python scripts/serve_etl.py CHEMIN_WORKSPACE

Le workspace doit contenir les scripts, les fichiers bruts,
les fichiers de reference, la documentation et une base
DuckDB initialisee.

Interface :

http://127.0.0.1:4200

## 11. Planification

- Workflow : Italy-Travel-ETL
- Deployment : italy-etl-daily-test
- Frequence : quotidienne
- Heure : 08:00
- Fuseau horaire : Africa/Tunis
- Limite de concurrence du runner : 1
- Environnement : copie isolee

Execution depuis l'interface Prefect :

- Nom : peculiar-junglefowl
- Statut : Completed
- Taches executees : 13
- Duree : 50 secondes

Le declenchement automatique a l'heure programmee reste
a observer.

## 12. Limites et ameliorations futures

- Prix des vols simules et non tarifs commerciaux reels.
- Temps de trajet estimes et non calcules a partir
  des horaires GTFS reels.
- Actualisation necessaire du flux GTFS de Milan.
- Couverture des transports de Florence incomplete.
- Historique des prix Airbnb insuffisant pour le
  modele temporel de Deep Learning.
- Previsions meteorologiques dependantes de l'API.
- Une activite ignoree en raison d'un prix manquant.
- Verification externe des tarifs a completer.
- Telechargements Airbnb et GTFS testes dans Prefect
  principalement en mode reutilisation locale.
- Rollback global du pipeline non valide.
- Tracabilite complete des nouveaux telechargements
  restant a tester.
- Les manifestes enrichis ont ete valides dans la
  copie isolee.

Le pipeline est valide en environnement de test.
La mise en production necessite des validations
complementaires.
