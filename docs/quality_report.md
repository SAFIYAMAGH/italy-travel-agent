# Rapport de validation du Data Warehouse

Date de validation : 2026-12-06

## 1. Volumes des donnees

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

## 2. Couverture geographique

| Ville | Attractions tarifees |
|---|---:|
| Rome | 30 |
| Florence | 30 |
| Milan | 30 |
| Total | 90 |

## 3. Resultats des validations

- 13 tables alimentees.
- 13 tables comparees au dictionnaire, 0 ecart.
- 0 anomalie sur les identifiants controles.
- 0 reference de ville invalide.
- 0 reference de source invalide.
- 18 controles de validite reussis.
- 0 controle de validite echoue.
- 53 tests automatises reussis en 4,02 secondes.

## 4. Gestion temporelle des taxes

Les taxes de sejour disposent de periodes de validite.

Le calcul prend en compte :
- La date du debut du sejour.
- Les changements de tarif pendant le sejour.
- Les plafonds de nuits taxables implementes.
- Le nombre de voyageurs soumis a la taxe.

Les tests de non-regression sont reussis.

## 5. Reproductibilite

Commandes de validation :

    python scripts/check_dictionary.py
    python scripts/check_warehouse.py
    python scripts/check_data_quality.py
    python -m pytest agent/ -v

## 6. Limites

- Les tarifs des vols sont simules.
- Les prix des hebergements proviennent de snapshots.
- Les tarifs touristiques peuvent evoluer.
- La disponibilite reelle des reservations reste a verifier.
- La fraicheur des donnees doit etre surveillee.
- La correspondance entre les POI et les transports reste a verifier.
- Le budget collectif complet reste a implementer.
- Les voyageurs totalement exoneres ne sont pas encore geres.
- Les controles SQL ne prouvent pas l'exactitude des sources externes.
- L'orchestration automatique avec Prefect reste a implementer.

## 7. Conclusion

Les controles structurels et les controles de validite
executes sur le Data Warehouse sont reussis.

Le socle de donnees est valide dans le perimetre teste.

## Validation du pipeline Prefect - 06/12/2026

### Orchestration ETL

- Prefect 3.9.6.
- Workflow : Italy-Travel-ETL.
- 13 taches orchestrees.
- 15 fichiers bruts valides.
- 18 controles qualite reussis.
- 13 tables conformes au dictionnaire.
- 82436 enregistrements dans DuckDB.

### Test volontaire d'echec

Execution : iron-ibis.

- Archive GTFS de Milan volontairement invalide.
- 14 fichiers valides et 1 fichier invalide.
- Arret du pipeline apres 3 taches.
- 10 taches suivantes non executees.
- Archive restauree avec succes.
- Base de test intacte.
- Base originale intacte.

Resultat : test reussi.

### Test de reproductibilite

Execution : miniature-mastodon.

- 13 comparaisons SQL reussies.
- 0 comparaison echouee.
- 82388 lignes identiques sur le perimetre compare.
- Comparaison bidirectionnelle avec EXCEPT ALL.
- Previsions meteorologiques dynamiques exclues.
- Champ downloaded_on de dim_source exclu.

Resultat : test reussi.

### Tracabilite

- 12 fichiers Airbnb references.
- 3 fichiers GTFS references.
- 15 empreintes SHA-256.
- Dates historiques conservees.
- Distinction entre telechargement et reutilisation.

### Deploiement Prefect

- Deployment : italy-etl-daily-test.
- Planification quotidienne a 08:00.
- Fuseau horaire : Africa/Tunis.
- Execution depuis l'interface : peculiar-junglefowl.
- Statut : Completed.
- 13 taches executees en 50 secondes.

### Limites restantes

- Declenchement automatique a 08:00 non encore observe.
- Actualisation des flux GTFS necessaire.
- Temps de trajet estimes.
- Prix des vols simules.
- Verification externe des tarifs a completer.
- Historique temporel Airbnb insuffisant.
- Nouveaux telechargements a tester dans Prefect.
- Rollback global du pipeline non valide.
- Manifestes enrichis valides dans la copie isolee.

Conclusion : pipeline valide en environnement de test.
