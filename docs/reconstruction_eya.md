# Reconstruction du projet par Eya Kouki

Date : 18 décembre 2026

## Objectif

Reconstituer un environnement autonome sans récupérer
la base DuckDB, les fichiers bruts ou les modèles
entraînés de Safiya Magherbi.

## Environnement

- Python 3.13.1
- DuckDB 2.0.1
- Prefect 3.9.6
- Pyosmium 4.4.0
- XGBoost 3.4.1
- Scikit-learn 1.9.1
- PyTorch 2.15.0 CPU

## Data Warehouse

- 13 tables conformes au dictionnaire.
- 66 690 hébergements.
- 18 915 points d'intérêt OpenStreetMap.
- 672 tarifs de vols simulés.
- 90 attractions tarifées.
- 4 périodes de taxe de séjour.
- 983 estimations de trajet.
- 1 143 enregistrements météorologiques.
- 730 dates.

## Contribution personnelle

Les serveurs Overpass testés étaient indisponibles
depuis l'environnement local.

Une solution alternative a été développée avec :

- Des extraits OSM PBF régionaux.
- Une extraction locale avec Pyosmium.
- Un filtrage géographique à 25 km.
- Des identifiants dérivés des objets OSM.
- Un chargement transactionnel des POI.
- Un manifeste de provenance et des empreintes SHA-256.
- Une intégration conditionnelle dans Prefect.

### Résultats des POI

| Ville | POI |
|---|---:|
| Rome | 7219 |
| Florence | 2951 |
| Milan | 8745 |
| Total | 18915 |

## Validation

- 15/15 contrôles des fichiers bruts.
- 3/3 contrôles des fichiers PBF.
- 13 tables conformes au dictionnaire.
- 18/18 contrôles qualité des données.
- 53/53 tests de l'agent.
- 3/3 scénarios de planification réussis.
- 65/65 tests ML/DL.
- 4/4 modèles sauvegardés et vérifiés.
- 300 prédictions synthétiques exportées.
- 20/20 contrôles qualité des prédictions.
- Workflow Prefect PBF : 14/14 tâches terminées.
- Base originale protégée pendant les tests.
- Test d'échec volontaire du contrôle PBF réussi.

## Limites

La collecte PBF et la collecte Overpass ne partagent
pas exactement le même périmètre géographique ni
les mêmes règles de déduplication.

Les coordonnées des surfaces sont approximatives.

Les vols sont simulés et les temps de trajet estimés.

Les flux GTFS de Milan doivent être actualisés.

Les modèles ML/DL ont été validés exclusivement
sur des données synthétiques.

Une erreur asyncio WinError 10054 non bloquante
a été observée pendant l'exécution Prefect sous Windows.

## Prochaines étapes

- RAG touristique multilingue.
- Enrichissement de l'agent.
- API backend.
- Cartographie interactive.
- Interface utilisateur immersive.
- Intégration ML/DL et Business Intelligence.
- Benchmark et validation finale.
