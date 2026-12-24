# M4 - Prevision des prix sur les donnees historiques AirROI

## 1. Objectif

Predire le tarif journalier moyen mensuel des hebergements
touristiques a Rome, Florence et Milan.

L'objectif est d'aider le voyageur a anticiper son budget
d'hebergement avant la planification de son sejour.

## 2. Source et autorisation

Source : AirROI
https://www.airroi.com/data-portal

Les echantillons publics sont utilises dans le cadre d'un
projet academique non commercial, conformement a la
confirmation ecrite recue d'AirROI.

La redistribution des donnees individuelles est interdite.
Seuls les resultats agreges, tableaux et figures autorises
destines a l'evaluation academique sont publies.

Les CSV bruts, donnees individuelles transformees,
predictions detaillees et modeles entraines restent locaux.

## 3. Description du dataset

Periode : novembre 2025 - octobre 2026.

| Ville | Observations | Hebergements |
|---|---:|---:|
| Rome | 1153 | 100 |
| Florence | 1180 | 99 |
| Milan | 1192 | 100 |
| Total | 3525 | 299 |

Les hebergements sont identifies par le couple
ville-identifiant.

La variable cible est native_rate_avg, correspondant au
tarif journalier moyen mensuel en monnaie locale.
La devise attendue pour les marches italiens est l'EUR.

Ces tarifs historiques ne constituent pas des prix
garantis de reservation.

## 4. Preparation des donnees

- Verification des empreintes SHA-256.
- Validation des identifiants et des dates.
- Controle des prix positifs et finis.
- Detection des doublons.
- Construction de sequences de trois mois historiques.
- Prediction du prix du mois suivant.
- Export local au format Parquet.

Nombre de sequences obtenues : 2628.

Variables explicatives :

- lag_1 : prix du mois precedent.
- lag_2 : prix deux mois auparavant.
- lag_3 : prix trois mois auparavant.

## 5. Separation temporelle

| Ensemble | Periode cible | Sequences |
|---|---|---:|
| Train | Fevrier - Juin 2026 | 1462 |
| Validation | Juillet - Aout 2026 | 580 |
| Test | Septembre - Octobre 2026 | 586 |

Les modeles sont ajustes uniquement sur le train.

La selection est effectuee sur la MAE de validation.
Le test final est reserve au modele selectionne.

Les predictions sont effectuees a un mois avec des
prix historiques observes et sans reentrainement sur le test.

## 6. Modeles compares

- Baseline Mean.
- Baseline Persistence.
- XGBoost.
- LSTM.
- Transformer.

Les reseaux de neurones sont entraines pendant 20 epochs.

## 7. Resultats de validation

| Modele | MAE | RMSE | MAPE |
|---|---:|---:|---:|
| Baseline Persistence | 16.1069 | 34.8903 | 8.1407 |
| LSTM | 19.0329 | 36.3410 | 11.5358 |
| Transformer | 21.3751 | 41.3507 | 11.4806 |
| XGBoost | 23.4135 | 43.1947 | 14.3699 |
| Baseline Mean | 25.9523 | 67.2740 | 13.5890 |

Le modele Baseline Persistence obtient la plus faible MAE.

Il presente une reduction de la MAE de 37.9 % par rapport
a la baseline utilisant la moyenne des trois derniers mois.

## 8. Evaluation finale

Modele selectionne : Baseline Persistence.

| Metrique | Resultat |
|---|---:|
| MAE | 16.9863 EUR |
| RMSE | 35.9828 EUR |
| MAPE | 8.0693 % |

### Evaluation par ville

| Ville | Observations | MAE | RMSE | MAPE |
|---|---:|---:|---:|---:|
| Florence | 197 | 15.6447 | 27.2527 | 8.0824 |
| Milan | 199 | 14.5427 | 28.4011 | 8.3028 |
| Rome | 190 | 20.9368 | 48.7690 | 7.8110 |

## 9. Interpretation scientifique

La baseline de persistance depasse les modeles complexes
dans cette experimentation.

La stabilite possible des prix a court terme, le faible
nombre de variables explicatives et la duree limitee de
l'historique constituent des hypotheses explicatives.

Ces hypotheses ne constituent pas une preuve causale.

Le benchmark montre l'importance de comparer les
modeles complexes avec des references simples.

## 10. Validation technique

- 74 tests unitaires ML/DL reussis.
- 29 controles qualite des donnees reussis.
- 30 controles qualite des resultats reussis.
- 5 modeles sauvegardes et verifies.
- 3486 predictions exportees localement.
- 4 figures scientifiques agregees.

## 11. Figures

![Repartition du dataset](figures/airroi/20261224_100024_883095/01_dataset_distribution.png)

![Comparaison des modeles](figures/airroi/20261224_100024_883095/02_model_comparison.png)

![Evaluation par ville](figures/airroi/20261224_100024_883095/03_test_performance_by_city.png)

![Prix observes et predits](figures/airroi/20261224_100024_883095/04_observed_vs_predicted.png)

## 12. Limites

- Echantillon limite a 299 couples ville-identifiant.
- Historique limite a douze mois.
- Generalisation pluriannuelle non demonstratee.
- Trois variables historiques uniquement.
- Evaluation sur les hebergements de l'echantillon,
  sans demonstration de generalisation aux nouveaux logements.
- Horizon de prediction limite a un mois.
- Absence de validation pour une utilisation commerciale.

Le modele reste experimental et non pret pour la production.

## 13. Reproductibilite

Environnement : Python 3.13, PyTorch CPU.

Installer les dependances :

    python -m pip install -r requirements-ml-report.txt

Apres obtention autorisee des trois CSV AirROI :

    python -m ml.prepare_airroi_data
    python -m ml.check_airroi_data
    python -m pytest ml/tests/ -q
    python -m ml.train_airroi

Utiliser ensuite le run ID genere :

    python -m ml.check_airroi_results --run-id RUN_ID
    python -m ml.plot_airroi_results --run-id RUN_ID

Run experimental de reference :

20261224_100024_883095

Les resultats synthetiques precedents sont conserves
separement des resultats historiques AirROI.

## 14. Reference

AirROI - Airbnb Data Portal.
https://www.airroi.com/data-portal
