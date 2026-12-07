# Planificateur de voyage agentique en Italie

Agent qui planifie un voyage à Rome, Florence ou Milan sous contrainte de budget.
Projet réalisé par Eya Kouki et Safiya Magherbi.

## Objectif du projet

Developper une plateforme intelligente de planification de voyages
en Italie, capable de proposer un sejour personnalise en tenant
compte du budget, des preferences, des contraintes temporelles
et des donnees touristiques disponibles.

Destinations couvertes :

- Rome
- Florence
- Milan

## Architecture generale

```mermaid
flowchart TD
    A[Sources de donnees] --> B[Pipeline ETL - Prefect]
    B --> C[(Data Warehouse DuckDB)]
    C --> D[Agent de planification]
    C --> E[Deep Learning - A developper]
    C --> F[Power BI - A developper]
    G[RAG - A developper] --> D
    E --> D
    D --> H[Interface utilisateur - A developper]
```

## Modules du projet

| Module | Description | Etat |
|---|---|---|
| M1 | Collecte, ETL et Data Warehouse | Valide en environnement de test, finalisation documentaire |
| M2 | RAG touristique multilingue | A poursuivre |
| M3 | Agent de planification | Prototype fonctionnel |
| M4 | Prediction des prix par Deep Learning | A poursuivre |
| M5 | Tableaux de bord Power BI | A poursuivre |
| M6 | Interface utilisateur et carte 3D | A poursuivre |
| M7 | Benchmark et evaluation de l'agent | A poursuivre |
| M8 | Conseils meteorologiques et preparation du voyage | A poursuivre |

## Technologies utilisees

- Python
- DuckDB
- Prefect
- Pandas
- NumPy
- Pydantic
- Requests
- Holidays
- Pytest
- Git et GitHub

## Sources de donnees

- Inside Airbnb : hebergements et prix affiches.
- OpenStreetMap : points d'interet touristiques.
- GTFS : donnees de transport disponibles.
- Open-Meteo : previsions et historiques meteorologiques.
- Sites officiels : tarifs touristiques et taxes de sejour.
- Donnees simulees : prix des vols.

Les prix des vols sont explicitement identifies comme simules.
Les durees de transport actuelles sont des estimations.

## Resultats du Data Warehouse

Resultats observes le 6 decembre 2026.

| Indicateur | Resultat |
|---|---:|
| Villes couvertes | 3 |
| Tables DuckDB | 13 |
| Sources referencees | 6 |
| Hebergements nettoyes | 66690 |
| Points d'interet | 11993 |
| Tarifs de vols simules | 672 |
| Attractions tarifees | 90 |
| Tarifs de taxe touristique | 4 |
| Temps de trajet estimes | 983 |
| Enregistrements meteorologiques | 1143 |
| Dates | 730 |
| Total des enregistrements | 82436 |

## Pipeline ETL

Le workflow Italy-Travel-ETL est orchestre par Prefect.

Il comporte 13 taches :

1. Extraction Airbnb.
2. Extraction GTFS.
3. Validation des fichiers bruts.
4. Nettoyage et chargement Airbnb.
5. Chargement de la dimension date.
6. Chargement des points d'interet.
7. Chargement des temps de trajet.
8. Generation des tarifs de vols simules.
9. Chargement des activites et taxes.
10. Chargement meteorologique.
11. Verification du dictionnaire de donnees.
12. Controle d'integrite du warehouse.
13. Controle qualite des donnees.

## Validation et tests

| Test | Resultat |
|---|---|
| Tests automatises de l'agent | 53/53 |
| Controles qualite des donnees | 18/18 |
| Validation des fichiers bruts | 15/15 |
| Comparaison avec le dictionnaire | 13 tables, 0 ecart |
| Comparaisons de reproductibilite | 13/13 |
| Test volontaire d'echec | Reussi |
| Execution depuis Prefect | Reussie, 13 taches |

Le test volontaire d'echec confirme que le pipeline
interrompt les chargements lorsqu'une archive invalide
est detectee.

La reproductibilite a ete verifiee sur 82388 lignes,
hors previsions meteorologiques dynamiques et champ
downloaded_on de dim_source.

## Structure du projet

```text
italy-travel-agent/
|-- agent/          Agent et tests
|-- app/            Interface utilisateur
|-- benchmark/      Evaluation
|-- bi/             Business Intelligence
|-- data/           Donnees et schema SQL
|-- docs/           Documentation technique
|-- ml/             Machine Learning et Deep Learning
|-- rag/            Recherche documentaire
|-- scripts/        ETL et orchestration Prefect
|-- tests/          Tests
|-- requirements.txt
|-- README.md
```

## Installation

Cloner le projet :

```bash
git clone https://github.com/SAFIYAMAGH/italy-travel-agent.git
cd italy-travel-agent
```

Creer un environnement virtuel sous Windows :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Environnement valide : Python 3.13.16.

Les donnees brutes et les bases DuckDB ne sont pas
distribuees dans GitHub.

## Tests de l'agent

```powershell
python -m pytest agent/ -v
```

## Lancement de Prefect

Terminal 1 :

```powershell
prefect server start
```

Terminal 2 :

```powershell
prefect config set PREFECT_API_URL="http://127.0.0.1:4200/api"
```

Executer le pipeline avec un workspace de test prepare :

```powershell
python scripts/prefect_etl.py CHEMIN_WORKSPACE
```

Activer le deploiement :

```powershell
python scripts/serve_etl.py CHEMIN_WORKSPACE
```

Interface Prefect :

http://127.0.0.1:4200

## Planification automatique

- Deployment : italy-etl-daily-test
- Frequence : quotidienne
- Heure : 08:00
- Fuseau horaire : Africa/Tunis
- Environnement : copie de test isolee

Le lancement depuis l'interface graphique a ete valide.
Le declenchement automatique a l'heure programmee
reste a observer.

## Documentation technique

- [Dictionnaire de donnees](docs/data_dictionary.md)
- [Notes sur les donnees](docs/data_notes.md)
- [Rapport qualite](docs/quality_report.md)
- [Pipeline ETL et Prefect](docs/etl_pipeline.md)

## Limites actuelles

- Prix des vols simules.
- Temps de trajet estimes.
- Flux GTFS de Milan a actualiser.
- Couverture des transports de Florence incomplete.
- Historique temporel des prix Airbnb insuffisant.
- Dependances aux API externes.
- Verification externe des tarifs a completer.
- Rollback global du pipeline non valide.
- Nouveaux telechargements Airbnb et GTFS a tester
  dans le workflow orchestre.

Le pipeline est actuellement valide en environnement
de test et non en production.

## M4 - Accommodation Price Forecasting

### Current status

Synthetic technical prototype validated.
Real-data scientific evaluation pending.

### Implemented models

- Baseline Mean
- XGBoost
- LSTM
- Transformer

### Technical achievements

- Monthly temporal sequence generation.
- Chronological train, validation and test split.
- Training-only normalization.
- Comparative evaluation using MAE, RMSE and MAPE.
- Model serialization and verified reloading.
- Prediction without retraining.
- CSV exports for Power BI.
- Dynamic experiment identifiers.

### Validation results

| Component | Result |
|---|---|
| Unit and integration tests | 65/65 passed |
| Prediction quality checks | 20/20 passed |
| Saved and verified models | 4/4 |
| Exported synthetic predictions | 300 |

### Installation

```powershell
python -m pip install -r requirements-ml.txt
python -m pip install -r requirements-ml-cpu.txt
```

### Run the synthetic experiment

```powershell
python -m pytest ml/tests/ -v
python -m ml.train_pipeline
python -m ml.save_artifacts
```

### Documentation

See [M4 Technical Documentation](docs/ml_pipeline.md).

### Important limitations

AirROI academic usage authorization is pending.
All trained models and evaluation results are synthetic.
The forecasting module is not production-ready.
