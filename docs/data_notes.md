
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
