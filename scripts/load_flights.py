"""SM-10 : vols simules Tunis -> aeroports des 3 villes (aller-retour, en euros).
Prix = (BASE + PER_KM * distance) * saison * delai de reservation * aeroport * bruit (+-5 %, graine fixe)."""
from datetime import date

import duckdb
import numpy as np
import pandas as pd

DB = "data/warehouse.duckdb"
SOURCE = "sim_flight_v1"
SEED = 42
BASE, PER_KM = 45.0, 0.10          # a calibrer avec des prix reels releves a la main
ORIGIN = ("TUN", 36.851, 10.227)
AIRPORTS = {                        # city_id : (code, lat, lon, coefficient aeroport)
    1: [("FCO", 41.800, 12.239, 1.00), ("CIA", 41.799, 12.595, 0.90)],
    2: [("FLR", 43.810, 11.205, 1.00), ("PSA", 43.684, 10.393, 0.92)],
    3: [("MXP", 45.630, 8.723, 1.00), ("LIN", 45.445, 9.277, 1.05), ("BGY", 45.674, 9.704, 0.90)],
}
SEASON = {1: 0.90, 2: 0.90, 3: 1.00, 4: 1.10, 5: 1.15, 6: 1.25,
          7: 1.50, 8: 1.50, 9: 1.25, 10: 1.10, 11: 0.95, 12: 1.15}
DAYS_BEFORE = [3, 7, 14, 21, 30, 45, 60, 90]


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = (np.sin((p2 - p1) / 2) ** 2
         + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2)
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


def booking_mult(days):
    if days < 7:
        return 1.60
    if days < 14:
        return 1.35
    if days < 30:
        return 1.15
    if days < 60:
        return 1.00
    return 0.90


def main():
    rng = np.random.default_rng(SEED)
    rows = []
    for city_id, airports in AIRPORTS.items():
        for code, lat, lon, coef in airports:
            km = haversine_km(ORIGIN[1], ORIGIN[2], lat, lon)
            for month in range(1, 13):
                for days in DAYS_BEFORE:
                    price = ((BASE + PER_KM * km) * SEASON[month] * booking_mult(days)
                             * coef * rng.uniform(0.95, 1.05))
                    rows.append((f"{ORIGIN[0]}-{code}-m{month:02d}-d{days:03d}", city_id, code,
                                 ORIGIN[0], round(price, 2), month, days, SOURCE, True))

    df = pd.DataFrame(rows, columns=["flight_id", "city_id", "airport", "origin", "price_eur",
                                     "travel_month", "days_before_booking", "source_id", "is_simulated"])
    con = duckdb.connect(DB)
    con.execute("DELETE FROM fact_flight_price WHERE source_id = ?", [SOURCE])
    con.register("df", df)
    con.execute("INSERT INTO fact_flight_price SELECT * FROM df")
    con.execute("DELETE FROM dim_source WHERE source_id = ?", [SOURCE])
    con.execute("""INSERT INTO dim_source (source_id, description, url, license, downloaded_on, is_simulated)
                   VALUES (?,?,?,?,?,?)""",
                [SOURCE, "Vols simules : distance, saison, delai de reservation (voir docs/data_notes.md)",
                 None, "n/a", date.today(), True])
    print(con.execute("""SELECT c.city_name, COUNT(*) n, ROUND(MIN(price_eur)) mini,
                                ROUND(AVG(price_eur)) moyen, ROUND(MAX(price_eur)) maxi
                         FROM fact_flight_price f JOIN dim_city c USING (city_id)
                         GROUP BY 1 ORDER BY 1""").fetchall())
    con.close()


if __name__ == "__main__":
    main()
