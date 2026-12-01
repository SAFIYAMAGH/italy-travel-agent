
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
