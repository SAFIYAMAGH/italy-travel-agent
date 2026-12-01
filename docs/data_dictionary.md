# Dictionnaire de données de l'entrepôt

Base : `data/warehouse.duckdb` (DuckDB). Définition des tables : `data/schema.sql`.
Version du 1er décembre 2026. Les règles de nettoyage sont dans `docs/data_notes.md`.

## Schéma en étoile

Quatre tables de faits (prix des annonces, des vols, des activités, temps de trajet) tournent autour des dimensions ville, quartier et source. Le schéma SQL ne déclare que les clés primaires des dimensions : les liens ci-dessous sont des liens logiques, respectés par le script de chargement.

```mermaid
erDiagram
  dim_city ||--o{ dim_neighbourhood : contient
  dim_city ||--o{ fact_listing_price : situe
  dim_neighbourhood ||--o{ fact_listing_price : localise
  dim_city ||--o{ fact_flight_price : dessert
  dim_city ||--o{ fact_activity_price : propose
  dim_city ||--o{ fact_transit_time : couvre
  dim_neighbourhood ||--o{ fact_transit_time : part_de
  dim_source ||--o{ fact_listing_price : source
  dim_source ||--o{ fact_flight_price : source
  dim_source ||--o{ fact_activity_price : source
  dim_source ||--o{ fact_transit_time : source
  dim_city {
    INTEGER city_id PK
    VARCHAR city_name
  }
  dim_neighbourhood {
    INTEGER neighbourhood_id PK
    INTEGER city_id FK
    VARCHAR name
  }
  dim_source {
    VARCHAR source_id PK
    BOOLEAN is_simulated
  }
  dim_date {
    DATE date_id PK
  }
  fact_listing_price {
    BIGINT listing_id
    INTEGER city_id FK
    INTEGER neighbourhood_id FK
    VARCHAR source_id FK
    DOUBLE price_per_night
  }
  fact_flight_price {
    VARCHAR flight_id
    INTEGER city_id FK
    VARCHAR source_id FK
    DOUBLE price_eur
  }
  fact_activity_price {
    VARCHAR activity_id
    INTEGER city_id FK
    VARCHAR source_id FK
    DOUBLE price_eur
  }
  fact_transit_time {
    INTEGER city_id FK
    INTEGER neighbourhood_id FK
    VARCHAR source_id FK
    DOUBLE minutes
  }
```

`dim_date` n'est pas encore reliée aux faits (voir « À compléter »).

## Règles générales

- Tout fait porte `source_id` (d'où vient la donnée) et `is_simulated` (vrai si la donnée est simulée). C'est une règle du contrat d'interface (`docs/contract.json`).
- Les prix sont en euros. Le fichier Inside Airbnb les affiche avec le symbole `$` : la valeur est traitée comme de l'euro (devise locale), à confirmer sur le site d'Inside Airbnb.
- Les clés `city_id` valent 1 pour Rome, 2 pour Florence, 3 pour Milan.

## Dimensions

### dim_city

Une ligne par ville (3 lignes).

| Colonne | Type | Rôle |
| --- | --- | --- |
| `city_id` | INTEGER | Clé primaire : 1 Rome, 2 Florence, 3 Milan |
| `city_name` | VARCHAR | Nom de la ville |
| `center_lat` | DOUBLE | Latitude du centre (valeur saisie dans `load_airbnb.py`) |
| `center_lon` | DOUBLE | Longitude du centre ; sert au calcul de `dist_center_km` |

### dim_source

Une ligne par source de données (2 lignes : `inside_airbnb`, `sim_flight_v1`).

| Colonne | Type | Rôle |
| --- | --- | --- |
| `source_id` | VARCHAR | Clé primaire : identifiant de la source |
| `description` | VARCHAR | Description de la source |
| `url` | VARCHAR | Adresse de la source (vide pour une source simulée) |
| `license` | VARCHAR | Licence (CC BY 4.0 pour Inside Airbnb) |
| `downloaded_on` | DATE | Date d'exécution du chargement, pas celle du téléchargement (celle-ci est dans `docs/raw_manifest.json`) |
| `is_simulated` | BOOLEAN | Vrai si la source est simulée |

### dim_neighbourhood

Une ligne par quartier et par ville.

| Colonne | Type | Rôle |
| --- | --- | --- |
| `neighbourhood_id` | INTEGER | Clé primaire, numéro attribué au chargement (peut changer si on recharge) |
| `city_id` | INTEGER | Ville du quartier (lien vers `dim_city`) |
| `name` | VARCHAR | Nom normalisé : les noms tout en majuscules (Milan) passent en casse titre, les chiffres romains de Rome sont conservés |

### dim_date

Vide pour l'instant. Prévue pour relier les faits aux saisons et jours fériés.

| Colonne | Type | Rôle |
| --- | --- | --- |
| `date_id` | DATE | Clé primaire : le jour |
| `year` | INTEGER | Année |
| `month` | INTEGER | Mois (1 à 12) |
| `dow` | INTEGER | Jour de la semaine (convention à fixer au chargement) |
| `season` | VARCHAR | Saison (valeurs à définir) |
| `is_holiday` | BOOLEAN | Vrai si jour férié |

## Faits

### fact_listing_price

Une ligne par annonce Inside Airbnb conservée après nettoyage (66 690 lignes : Rome 33 083, Florence 12 068, Milan 21 539).

| Colonne | Type | Rôle |
| --- | --- | --- |
| `listing_id` | BIGINT | Identifiant de l'annonce (colonne `id` d'Inside Airbnb) |
| `city_id` | INTEGER | Ville (lien vers `dim_city`) |
| `neighbourhood_id` | INTEGER | Quartier (lien vers `dim_neighbourhood`, depuis `neighbourhood_cleansed`) |
| `name` | VARCHAR | Titre de l'annonce, coupé à 200 caractères |
| `room_type` | VARCHAR | Type de logement (logement entier, chambre privée, etc.) |
| `accommodates` | INTEGER | Nombre de voyageurs que le logement peut accueillir |
| `bedrooms` | DOUBLE | Nombre de chambres (souvent vide) |
| `price_per_night` | DOUBLE | Prix du logement entier par nuit, en euros, entre 15 et 1500 ; pas un prix par personne |
| `review_score` | DOUBLE | Note moyenne des avis (colonne `review_scores_rating`, peut être vide) |
| `n_reviews` | INTEGER | Nombre d'avis |
| `minimum_nights` | INTEGER | Nombre minimum de nuits par séjour |
| `lat` | DOUBLE | Latitude |
| `lon` | DOUBLE | Longitude |
| `dist_center_km` | DOUBLE | Distance au centre de la ville en km (formule de Haversine, arrondie à 2 décimales, au plus 25) |
| `source_id` | VARCHAR | Toujours `inside_airbnb` |
| `is_simulated` | BOOLEAN | Toujours faux |

### fact_flight_price

Vide pour l'instant. Recevra les vols simulés (carte SM-10).

| Colonne | Type | Rôle |
| --- | --- | --- |
| `flight_id` | VARCHAR | Identifiant du vol |
| `city_id` | INTEGER | Ville de destination (lien vers `dim_city`) |
| `airport` | VARCHAR | Code de l'aéroport d'arrivée |
| `origin` | VARCHAR | Code de l'aéroport de départ (par exemple `TUN`) |
| `price_eur` | DOUBLE | Prix du billet en euros |
| `travel_month` | INTEGER | Mois du voyage (1 à 12) |
| `days_before_booking` | INTEGER | Délai de réservation en jours |
| `source_id` | VARCHAR | `sim_flight_v1` pour les vols simulés |
| `is_simulated` | BOOLEAN | Vrai pour les vols simulés |

### fact_activity_price

Vide pour l'instant. Recevra les tarifs d'entrée relevés sur les sites officiels (cartes EK-08 et SM-06).

| Colonne | Type | Rôle |
| --- | --- | --- |
| `activity_id` | VARCHAR | Identifiant de l'activité |
| `city_id` | INTEGER | Ville (lien vers `dim_city`) |
| `name` | VARCHAR | Nom de l'activité |
| `price_eur` | DOUBLE | Prix d'entrée en euros |
| `indoor` | BOOLEAN | Vrai si l'activité est en intérieur (sert au levier météo) |
| `url` | VARCHAR | Page officielle où le prix a été relevé |
| `price_date` | DATE | Date du relevé du prix |
| `source_id` | VARCHAR | Source du prix |
| `is_simulated` | BOOLEAN | Vrai si le prix est simulé |

### fact_transit_time

Vide pour l'instant. Recevra les temps de trajet entre quartiers et sites majeurs (carte SM-08).

| Colonne | Type | Rôle |
| --- | --- | --- |
| `city_id` | INTEGER | Ville (lien vers `dim_city`) |
| `neighbourhood_id` | INTEGER | Quartier de départ (lien vers `dim_neighbourhood`) |
| `poi_id` | VARCHAR | Identifiant du site d'arrivée (pas encore de table des lieux) |
| `minutes` | DOUBLE | Durée du trajet en minutes |
| `method` | VARCHAR | Méthode de calcul : `gtfs` ou `haversine` |
| `source_id` | VARCHAR | Source du calcul |
| `is_simulated` | BOOLEAN | Vrai si le temps est simulé |

## Correspondance avec le contrat d'interface

L'outil `search_hotels` du contrat s'appuie sur `fact_listing_price` : `listing_id`, `name`, `price_per_night`, `lat`, `lon` et `dist_center_km` sont des colonnes de la table, et `neighbourhood` vient de `dim_neighbourhood.name`.

## À compléter

- Tables de logs de l'agent `fact_agent_run` et `fact_agent_iteration` (carte EK-09), absentes du schéma.
- Table météo (carte SM-07) et table de la taxe de séjour (cartes EK-08 et SM-06).
- Table des lieux (carte EK-06) : `poi_id` n'a pas encore de dimension.
- `dim_date` : aucune table de faits ne porte de colonne `date_id` (seulement `price_date` et `travel_month`).
- `dim_source` : ajouter `sim_hotel_v1` et `sim_activity_v1` si les données simulées de `agent/tools_sim.py` sont un jour chargées.
