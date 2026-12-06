# Dictionnaire de données de l'entrepôt

Base : `data/warehouse.duckdb` (DuckDB). Définition des tables : `data/schema.sql`.
Version du 2 décembre 2026. Les règles de nettoyage sont dans `docs/data_notes.md`.

## Schéma en étoile

Quatre tables de faits de prix et de temps (annonces, vols, activités, trajets) tournent autour des dimensions ville, quartier et source. S'y ajoutent la météo, la taxe de séjour et deux tables de journal de l'agent. Le schéma SQL ne déclare que les clés primaires des dimensions : les liens ci-dessous sont des liens logiques, respectés par le script de chargement.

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
  dim_city ||--o{ fact_weather : observe
  dim_city ||--o{ fact_tourist_tax : applique
  dim_source ||--o{ fact_weather : source
  dim_source ||--o{ fact_tourist_tax : source
  fact_agent_run ||--o{ fact_agent_iteration : contient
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
  fact_weather {
    INTEGER city_id FK
    DATE date
    VARCHAR kind
    VARCHAR source_id FK
  }
  fact_tourist_tax {
    INTEGER city_id FK
    DOUBLE tax_per_night_eur
    VARCHAR source_id FK
  }
  fact_agent_run {
    VARCHAR run_id PK
    VARCHAR status
    DOUBLE final_cost
  }
  fact_agent_iteration {
    VARCHAR run_id FK
    INTEGER iteration
    VARCHAR lever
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

Une ligne par source de données (5 lignes au 2 décembre : `inside_airbnb`, `sim_flight_v1`, `open_meteo`, `haversine_v1`, `official_site`).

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

Dimension temporelle couvrant la periode du 01/01/2026
au 31/12/2027.

Granularite : une ligne par jour.

| Colonne | Type | Description |
|---|---|---|
| `date_id` | DATE | Cle primaire : date du jour |
| `year` | INTEGER | Annee |
| `month` | INTEGER | Mois de 1 a 12 |
| `dow` | INTEGER | Jour ISO : lundi = 1, dimanche = 7 |
| `season` | VARCHAR | Winter, Spring, Summer, Autumn |
| `is_holiday` | BOOLEAN | Jour ferie national italien |

**Source :** generation Python et bibliotheque holidays 0.109.

**Script ETL :** scripts/load_date.py.

**Resultats :**
- 730 dates uniques.
- 27 jours feries identifies.
- Spring : 184 jours.
- Summer : 184 jours.
- Autumn : 182 jours.
- Winter : 180 jours.

**Controle qualite :**
- Valeurs manquantes : 0.
- Valeurs invalides : 0.
- Doublons : 0.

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

672 lignes de vols simulés (carte SM-10) : 12 mois, 8 délais de réservation (3 à 90 jours), prix de 73,32 à 364,70 euros. Règles de calibrage dans `docs/data_notes.md`.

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

Tarifs d'entrée relevés à la main sur les sites officiels (cartes EK-08 et SM-06) : plein tarif adulte, acheté le jour même, hors frais de réservation. Relevé en cours : 45 attractions prévues (15 par ville), seules celles avec prix, adresse et date sont chargées.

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

983 lignes (carte SM-08) : 5 quartiers de Florence, 15 de Rome et 87 de Milan, chacun vers les sites majeurs de `data/poi_major.csv`. Méthode `haversine`, source `haversine_v1`.

| Colonne | Type | Rôle |
| --- | --- | --- |
| `city_id` | INTEGER | Ville (lien vers `dim_city`) |
| `neighbourhood_id` | INTEGER | Quartier de départ (lien vers `dim_neighbourhood`) |
| `poi_id` | VARCHAR | Identifiant du site d'arrivée (liste `data/poi_major.csv` ; table des lieux à venir, carte EK-06) |
| `minutes` | DOUBLE | Durée du trajet en minutes |
| `method` | VARCHAR | Méthode de calcul : `gtfs` ou `haversine` |
| `source_id` | VARCHAR | Source du calcul |
| `is_simulated` | BOOLEAN | Vrai si le temps est simulé |

### fact_weather

Météo par ville et par jour (carte SM-07) : 1 143 lignes, soit 365 jours de normales climatiques et 16 jours de prévision par ville.

| Colonne | Type | Rôle |
| --- | --- | --- |
| `city_id` | INTEGER | Ville (lien vers `dim_city`) |
| `date` | DATE | Jour (les normales sont placées en 2026) |
| `tmin` | DOUBLE | Température minimale en °C |
| `tmax` | DOUBLE | Température maximale en °C |
| `rain_prob` | DOUBLE | Prévision : probabilité de pluie en %. Normale : part des jours avec au moins 1 mm de pluie entre 2016 et 2025. Les deux ne mesurent pas exactement la même chose. |
| `wind` | DOUBLE | Vent maximal en km/h |
| `kind` | VARCHAR | `forecast` (prévision Open-Meteo) ou `normal` (moyenne 2016-2025 du même jour) |
| `source_id` | VARCHAR | `open_meteo` |
| `is_simulated` | BOOLEAN | Toujours faux |

### fact_tourist_tax

Taxe de séjour par ville (cartes EK-08 et SM-06) : 3 lignes. Sources secondaires à confirmer sur les sites des communes (voir `docs/data_notes.md`).

| Colonne | Type | Rôle |
| --- | --- | --- |
| `city_id` | INTEGER | Ville (lien vers `dim_city`) |
| `tax_per_night_eur` | DOUBLE | Taxe par personne et par nuit, en euros |
| `url` | VARCHAR | Page où le montant a été relevé |
| `price_date` | DATE | Date du relevé |
| `note` | VARCHAR | Catégorie retenue, durée maximale, réserves |
| `source_id` | VARCHAR | `official_site` (étiquette à corriger si la source reste secondaire) |
| `is_simulated` | BOOLEAN | Toujours faux |

| `valid_from` | DATE | Debut de validite du tarif |
| `valid_to` | DATE | Fin de validite incluse ; NULL si aucune fin connue |

Granularite : une ligne par ville et par periode de validite.

La date de releve (price_date) est distincte de la periode
d'application du tarif (valid_from et valid_to).


### fact_agent_run

Une ligne par exécution de l'agent (journal écrit par `agent/run_logger.py`). Alimente la BI de l'agent.

| Colonne | Type | Rôle |
| --- | --- | --- |
| `run_id` | VARCHAR | Identifiant de l'exécution (date, heure et suffixe aléatoire) |
| `logged_at` | TIMESTAMP | Moment de l'enregistrement |
| `city` | VARCHAR | Ville demandée |
| `days` | INTEGER | Durée du séjour en jours |
| `budget_eur` | DOUBLE | Budget demandé en euros |
| `tools_mode` | VARCHAR | `sim` (outils simulés) ou `real` (entrepôt) |
| `status` | VARCHAR | Résultat : success, needs_info, tool_error, blocked, impossible, levers_exhausted, stagnation, max_iterations |
| `message` | VARCHAR | Explication du résultat |
| `n_iterations` | INTEGER | Nombre d'itérations de la boucle |
| `initial_cost` | DOUBLE | Coût du premier plan |
| `final_cost` | DOUBLE | Coût du dernier plan |
| `saving` | DOUBLE | Économie réalisée entre le premier et le dernier plan |
| `duration_s` | DOUBLE | Durée en secondes |
| `tokens_in` | INTEGER | Jetons envoyés au modèle (vide tant que la boucle n'utilise pas de LLM) |
| `tokens_out` | INTEGER | Jetons reçus du modèle (idem) |

### fact_agent_iteration

Une ligne par itération de la boucle.

| Colonne | Type | Rôle |
| --- | --- | --- |
| `run_id` | VARCHAR | Exécution (lien vers `fact_agent_run`) |
| `iteration` | INTEGER | Numéro de l'itération, à partir de 1 |
| `lever` | VARCHAR | Levier appliqué : initial, cheaper_hotel, cheaper_flight, drop_activity |
| `total_cost` | DOUBLE | Coût total du plan à cette itération |
| `gap` | DOUBLE | Écart au budget (positif : dépassement) |
| `hotel` | VARCHAR | Nom de l'hébergement choisi |
| `flight_eur` | DOUBLE | Prix du vol choisi |
| `n_activities` | INTEGER | Nombre d'activités gardées |

## Correspondance avec le contrat d'interface

L'outil `search_hotels` du contrat s'appuie sur `fact_listing_price` : `listing_id`, `name`, `price_per_night`, `lat`, `lon` et `dist_center_km` sont des colonnes de la table, et `neighbourhood` vient de `dim_neighbourhood.name`.

Les autres outils lisent : `search_flights` dans `fact_flight_price`, `search_activities` dans `fact_activity_price`, `get_distance` dans `fact_transit_time`, `get_weather` dans `fact_weather`, et la taxe de séjour dans `fact_tourist_tax`.

## À compléter

- Table des lieux `dim_poi` (carte EK-06) : pas encore chargée, `poi_id` vient pour l'instant de `data/poi_major.csv`.
- `fact_activity_price` : tarifs encore à relever, surtout Milan et Rome (liste dans `data/prices_batch.txt`).
- `fact_tourist_tax` : confirmer les trois montants sur les sites des communes.
- `dim_date` : aucune table de faits ne porte de colonne `date_id` (seulement `price_date` et `travel_month`).
- `dim_source` : ajouter `sim_hotel_v1` et `sim_activity_v1` si les données simulées de `agent/tools_sim.py` sont un jour chargées.

### dim_poi

Dimension des points d'intérêt touristiques et gastronomiques
de Rome, Florence et Milan, collectés depuis OpenStreetMap
via l'API Overpass.

Granularité : une ligne par point d'intérêt.

| Colonne | Type | Description |
|---|---|---|
| `poi_id` | VARCHAR | Identifiant unique du point d'intérêt |
| `city_id` | INTEGER | Identifiant de la ville (dim_city) |
| `name` | VARCHAR | Nom du point d'intérêt |
| `category` | VARCHAR | Catégorie principale du lieu |
| `subtype` | VARCHAR | Sous-catégorie ou spécialité |
| `lat` | DOUBLE | Latitude GPS |
| `lon` | DOUBLE | Longitude GPS |
| `dist_center_km` | DOUBLE | Distance au centre-ville en kilomètres |
| `address` | VARCHAR | Adresse du lieu, si disponible |
| `website` | VARCHAR | Site web du lieu, si disponible |
| `source_id` | VARCHAR | Source des données (dim_source) |
| `is_simulated` | BOOLEAN | Indicateur de données simulées |

**Source :** OpenStreetMap via Overpass.

**Licence :** ODbL.

**Résultats du chargement :**
- Données collectées : 12 936 lieux.
- Données après nettoyage : 11 993 lieux.
- Rome : 5 634 lieux.
- Florence : 1 612 lieux.
- Milan : 4 747 lieux.

**Contrôles qualité :**
- Identifiants uniques : 11 993.
- Coordonnées GPS manquantes : 0.
- Coordonnées GPS invalides : 0.
- Distance maximale autorisée : 25 km.
- Lieux hors zone : 0.
- Toutes les données sont non simulées.
