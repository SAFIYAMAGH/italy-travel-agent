from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

DB = "data/warehouse.duckdb"
RAW = Path("data/raw/airbnb")

CITIES = {
    "rome":     (1, "Rome",     41.9028, 12.4964),
    "florence": (2, "Florence", 43.7731, 11.2560),
    "milan":    (3, "Milan",    45.4642, 9.1900),
}

# --- Règles de nettoyage (à citer dans le rapport) ---
PRICE_MIN = 15      # sous 15 EUR/nuit : erreur ou annonce factice
PRICE_MAX = 1500    # au-dessus de 1500 EUR/nuit : aberrant pour notre cible
MAX_DIST_KM = 25    # coordonnées hors de la ville : rejetées


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = p2 - p1
    dl = np.radians(lon2 - lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


def clean_price(s: pd.Series) -> pd.Series:
    return pd.to_numeric(
        s.astype(str).str.replace(r"[^\d.]", "", regex=True), errors="coerce")


def clean_name(s: pd.Series) -> pd.Series:
    s = s.astype(str).str.strip()
    return s.apply(lambda x: x.title() if x.isupper() else x)


def clean_city(key: str, meta: tuple, report: dict) -> pd.DataFrame:
    city_id, _, clat, clon = meta
    df = pd.read_csv(RAW / key / "listings.csv.gz", low_memory=False)
    n0 = len(df)

    out = pd.DataFrame({
        "listing_id": df["id"],
        "city_id": city_id,
        "neighbourhood": clean_name(df["neighbourhood_cleansed"]),
        "name": df["name"].astype(str).str.slice(0, 200),
        "room_type": df["room_type"],
        "accommodates": df["accommodates"],
        "bedrooms": df.get("bedrooms"),
        "price_per_night": clean_price(df["price"]),
        "review_score": df["review_scores_rating"],
        "n_reviews": df["number_of_reviews"],
        "minimum_nights": df["minimum_nights"],
        "lat": df["latitude"], "lon": df["longitude"],
    })

    out = out.drop_duplicates("listing_id")
    out = out.dropna(subset=["price_per_night", "lat", "lon", "accommodates"])
    out = out[out["price_per_night"].between(PRICE_MIN, PRICE_MAX)]
    out["dist_center_km"] = haversine_km(out["lat"], out["lon"], clat, clon).round(2)
    out = out[out["dist_center_km"] <= MAX_DIST_KM]

    report[key] = {"brut": n0, "propre": len(out),
                   "rejetees_pct": round(100 * (1 - len(out) / n0), 1)}
    return out



def main():

    # Nettoyage avant toute modification de DuckDB
    report, frames = {}, []

    for key, meta in CITIES.items():
        frames.append(clean_city(key, meta, report))

    df = pd.concat(frames, ignore_index=True)

    # Preparation des quartiers
    nb = df[["city_id", "neighbourhood"]].drop_duplicates().reset_index(drop=True)
    nb["neighbourhood_id"] = nb.index + 1

    df = df.merge(nb, on=["city_id", "neighbourhood"])
    df["source_id"] = "inside_airbnb"
    df["is_simulated"] = False

    con = duckdb.connect(DB)

    try:
        con.execute("BEGIN TRANSACTION")

        con.execute(
            Path("data/schema.sql").read_text(encoding="utf-8-sig")
        )

        # Rechargement des donnees Airbnb uniquement
        for t in ["fact_listing_price", "dim_neighbourhood"]:
            con.execute(f"DELETE FROM {t}")

        # Mise a jour des villes
        con.executemany(
            "INSERT OR REPLACE INTO dim_city VALUES (?,?,?,?)",
            [(m[0], m[1], m[2], m[3]) for m in CITIES.values()]
        )

        # Mise a jour de la source Airbnb uniquement
        con.execute("""
            INSERT OR REPLACE INTO dim_source VALUES
            (
                'inside_airbnb',
                'Inside Airbnb listings (prix affiches)',
                'https://insideairbnb.com/get-the-data/',
                'CC BY 4.0 (Inside Airbnb)',
                CURRENT_DATE,
                FALSE
            )
        """)

        # Chargement des quartiers
        con.execute("""
            INSERT INTO dim_neighbourhood
            SELECT neighbourhood_id, city_id, neighbourhood
            FROM nb
        """)

        # Chargement des hebergements
        con.execute("""
            INSERT INTO fact_listing_price
            SELECT listing_id, city_id, neighbourhood_id,
                   name, room_type, accommodates, bedrooms,
                   price_per_night, review_score, n_reviews,
                   minimum_nights, lat, lon, dist_center_km,
                   source_id, is_simulated
            FROM df
        """)

        con.execute("COMMIT")

    except Exception:
        con.execute("ROLLBACK")
        raise

    finally:
        con.close()

    print("Rapport de nettoyage :")

    for k, v in report.items():
        print(" ", k, v)

    with duckdb.connect(DB, read_only=True) as con:
        print(con.execute("""
            SELECT c.city_name,
                   COUNT(*) AS n,
                   ROUND(AVG(price_per_night), 1) AS prix_moyen,
                   ROUND(MEDIAN(price_per_night), 1) AS prix_median
            FROM fact_listing_price f
            JOIN dim_city c USING(city_id)
            GROUP BY 1
            ORDER BY 1
        """).df())


if __name__ == "__main__":
    main()
