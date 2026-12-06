
## Constats d'exploration (scrape de septembre 2026)
- listings : Rome 37 451, Florence 13 571, Milan 25 338 annonces.
- Prix au format "$66.00" (conversion en nombre nécessaire).
- Prix manquants dans listings : Rome 9,4 %, Florence 10,5 %, Milan 14,5 % (lignes supprimées au nettoyage).
- calendar.csv.gz : PAS de colonne price (colonnes : listing_id, date, available, minimum_nights, maximum_nights).
  Décision : le modèle DL s'appuiera sur listings.price et la disponibilité.
- Plage du calendrier : de septembre 2026 à septembre 2027.
- Quartiers : Milan en majuscules, Rome avec chiffres romains (normalisation adaptée).

## Règles de nettoyage et résultats (listings)
- Prix conservés entre 15 et 1500 EUR/nuit ; distance au centre <= 25 km ; lignes sans prix, coordonnées ou capacité supprimées.
- Rome : 37 451 -> 33 083 (11,7 % rejetées) ; Florence : 13 571 -> 12 068 (11,1 %) ; Milan : 25 338 -> 21 539 (15,0 %).
- Le rejet vient surtout des prix manquants (9,4 à 14,5 %) ; les seuils de prix et de distance en écartent moins de 2,5 %.
- Prix médian (EUR/nuit) : Florence 197,0 ; Rome 189,4 ; Milan 163,0.
- Le prix est celui du logement entier, pas par personne.
- Script relancé deux fois : mêmes résultats, aucun doublon.

## Résultats de vérification GTFS (1er décembre 2026)
- Rome : 436 lignes, 8 333 arrêts, validité 2026-11-23 -> 2027-01-06 (décembre couvert).
- Florence : 90 lignes (bus uniquement), 2 422 arrêts, validité jusqu'au 2026-12-31 (décembre couvert). Tramway non inclus.
- Milan : 170 lignes, 4 919 arrêts, validité 2026-10-26 -> 2026-11-30 (décembre NON couvert). Limite : service réduit les jours fériés de décembre non représenté.
- Rome et Florence : pas de calendar.txt, seulement calendar_dates.txt.
- 100 % des arrêts sont à moins de 30 km du centre pour les 3 villes.

## Temps de trajet (SM-08)

Méthode retenue : distance à vol d'oiseau (Haversine) entre le centre du quartier (moyenne des coordonnées de ses annonces) et chaque site de `data/poi_major.csv`, multipliée par 1,3 pour les détours. Durée = minimum entre la marche (5 km/h) et le transport (8 min d'accès et d'attente, puis 18 km/h). Colonne `method` = `haversine`, source `haversine_v1`.
Pourquoi pas le GTFS : le routage sur flux GTFS demande un algorithme complet, trop long pour le sprint. Les flux sont validés (`scripts/check_gtfs.py`) et gardés pour un affinement possible.
Limites : coordonnées des sites saisies à la main (à remplacer par la table d'EK-06), aucune prise en compte des horaires ni des correspondances.
Flux GTFS (vérifié le 1er déc. 2026 par `scripts/check_gtfs_dates.py`) : Rome valide jusqu'au 6 janv. 2027, Florence jusqu'au 31 déc. 2026, Milan expiré le 30 nov. 2026. La méthode Haversine s'applique aux trois villes pour avoir une règle unique.

## Vols simulés (SM-10)

Source : aucune donnée ouverte fiable. Prix simulés, `is_simulated = true`, source `sim_flight_v1`.
Règle : prix = (BASE + PER_KM x distance Haversine) x coefficient de saison x coefficient de délai de réservation x coefficient d'aéroport x bruit de plus ou moins 5 % (graine fixe 42).
Valeurs retenues après calibrage : BASE = A_REMPLIR, PER_KM = A_REMPLIR.
Relevés réels utilisés pour le calibrage (trajet, mois, prix, date de relevé) : A_REMPLIR.
Limite : un vrai prix dépend de la compagnie, du jour de la semaine et de la disponibilité, ce que cette règle ne modélise pas.

## Météo (SM-07)

Source : Open-Meteo (CC BY 4.0, usage non commercial), relevé le 1er déc. 2026. Table `fact_weather`.
Deux types de lignes : `forecast` (16 jours, du 1er au 16 déc.) et `normal` (moyenne 2016-2025 du même jour de l'année, 365 jours par ville).
Pour une date hors des 16 jours (par exemple le 20 déc.), l'outil `get_weather` renvoie la normale avec `kind = normal` : l'agent doit signaler que ce n'est pas une prévision.
Limite : la probabilité de pluie d'une prévision et la part de jours pluvieux d'une normale ne mesurent pas exactement la même chose.

## Tarifs d'entree et taxe de sejour (SM-06, EK-08)

- 90 attractions tarifees : 30 par ville.
- Rome : 30 attractions.
- Florence : 30 attractions.
- Milan : 30 attractions.
- Fichier source : data/activity_prices_fm.csv.
- Chargement : scripts/load_activity_prices.py.
- Chaque tarif charge dispose d'une URL et d'une date de releve.
- L'exactitude de chaque tarif externe reste a auditer.

### Taxes de sejour

Les references municipales sont enregistrees dans
data/tourist_tax_fm.csv.

Tarifs enregistres dans DuckDB :

- Rome : 6 EUR par nuit.
- Florence : 6 EUR par nuit.
- Milan : 9,50 EUR en 2026, a partir du 1er avril.
- Milan : 4,80 EUR a partir du 1er janvier 2027.

La table fact_tourist_tax contient 4 enregistrements.

Colonnes temporelles :
- valid_from
- valid_to

L'agent prend en compte :
- La date de depart.
- Les changements de tarif pendant le sejour.
- Les plafonds de nuits taxables implementes.
- Le nombre de voyageurs soumis a la taxe.

Les tests valident le comportement du programme
selon les regles et les tarifs enregistres.
Les exemptions et le budget collectif complet
restent a implementer.

## Points d'interet OpenStreetMap (EK-06)

- Source : OpenStreetMap.
- Licence : ODbL.
- Collecte : API Overpass.
- Script : scripts/load_poi.py.
- Table : dim_poi.
- Donnees brutes : 12 936 POI.
- Donnees nettoyees : 11 993 POI.

Repartition :
- Rome : 5 634.
- Florence : 1 612.
- Milan : 4 747.

Controles :
- Aucun identifiant duplique detecte.
- Aucune coordonnee GPS invalide detectee.
- Distance maximale au centre : 25 km.

La correspondance avec les POI utilises dans
fact_transit_time reste a verifier.

## Dimension temporelle

- Script : scripts/load_date.py.
- Table : dim_date.
- Periode : 2026-01-01 au 2027-12-31.
- Nombre de dates : 730.
- Jours feries nationaux italiens : 27.
- Attributs : annee, mois, jour, saison et jour ferie.

Le chargement est idempotent.

## Validation du Data Warehouse (6 decembre 2026)

- 13 tables alimentees.
- 82 436 lignes au total.
- 66 690 hebergements.
- 672 tarifs de vols simules.
- 11 993 points d'interet.
- 90 attractions tarifees.
- 730 dates.
- 983 temps de trajet estimes.
- 1 143 enregistrements meteorologiques.

Resultats :
- 0 anomalie sur les identifiants controles.
- 0 reference de ville invalide.
- 0 reference de source invalide.
- 18 controles de validite reussis.
- 53 tests automatises de l'agent reussis.

Scripts de validation :
- scripts/check_dictionary.py
- scripts/check_warehouse.py
- scripts/check_data_quality.py

Rapport detaille : docs/quality_report.md.

## Limites et travaux restants

- Calibrage des coefficients de simulation des vols.
- Actualisation des flux GTFS expires.
- Integration du tramway de Florence.
- Verification des tarifs sur les sites externes.
- Collecte de snapshots historiques pour le Deep Learning.
- Gestion du budget collectif complet.
- Orchestration ETL avec Prefect.

L'absence de prix dans calendar.csv.gz ne permet pas
a elle seule de construire une serie temporelle
historique des prix des hebergements.


## Conditions d'arrêt de l'agent (SM-13)

- `success` : plan conforme au budget.
- `needs_info` : informations manquantes ou invalides.
- `impossible` : même le plan minimal (vol et hôtel les moins chers, aucune activité) dépasse le budget.
- `levers_exhausted` : un plan moins cher existe, mais les leviers (2 essais maximum chacun) ne l'atteignent pas.
- `stagnation` : le coût ne baisse plus entre deux itérations.
- `max_iterations` : 6 itérations sans plan conforme.
- `tool_error` : erreur définitive d'un outil (ville invalide, aucun résultat).
- `blocked` : 3 erreurs d'outil passagères (API_ERROR) pendant l'exécution.
