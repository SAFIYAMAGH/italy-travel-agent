"""SM-07 : ingestion meteo Open-Meteo (previsions + normales 2016-2025).
Remplit fact_weather pour les villes de dim_city. Source : open_meteo (CC BY 4.0)."""
import json
import time
import urllib.parse
import urllib.request
from datetime import date

import duckdb
import pandas as pd

DB = "data/warehouse.duckdb"
SOURCE = "open_meteo"
FIRST_YEAR, LAST_YEAR = 2016, 2025
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


def get_json(url, params):
    full = url + "?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(full, timeout=60) as r:
                return json.load(r)
        except Exception as e:
            print("  nouvel essai :", e)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("Open-Meteo injoignable : " + url)


def main():
    con = duckdb.connect(DB)
    con.execute("""
        CREATE TABLE IF NOT EXISTS fact_weather (
            city_id INTEGER, date DATE, tmin DOUBLE, tmax DOUBLE,
            rain_prob DOUBLE, wind DOUBLE, kind VARCHAR,
            source_id VARCHAR, is_simulated BOOLEAN)""")
    cities = con.execute("SELECT city_id, city_name, center_lat, center_lon FROM dim_city").fetchall()
    rows = []
    for cid, name, lat, lon in cities:
        print(name)
        fc = get_json(FORECAST_URL, {
            "latitude": lat, "longitude": lon, "timezone": "Europe/Rome", "forecast_days": 16,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max"})
        d = fc["daily"]
        for i, day in enumerate(d["time"]):
            rows.append((cid, day, d["temperature_2m_min"][i], d["temperature_2m_max"][i],
                         d["precipitation_probability_max"][i], d["wind_speed_10m_max"][i], "forecast"))
        arch = get_json(ARCHIVE_URL, {
            "latitude": lat, "longitude": lon, "timezone": "Europe/Rome",
            "start_date": f"{FIRST_YEAR}-01-01", "end_date": f"{LAST_YEAR}-12-31",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max"})
        df = pd.DataFrame(arch["daily"])
        df["md"] = pd.to_datetime(df["time"]).dt.strftime("%m-%d")
        df["rain"] = df["precipitation_sum"] >= 1.0          # jour pluvieux : au moins 1 mm
        g = df.groupby("md").agg(tmin=("temperature_2m_min", "mean"),
                                 tmax=("temperature_2m_max", "mean"),
                                 wind=("wind_speed_10m_max", "mean"),
                                 rain=("rain", "mean"))
        for md, r in g.iterrows():
            if md == "02-29":
                continue
            rows.append((cid, f"2026-{md}", round(r.tmin, 1), round(r.tmax, 1),
                         round(r.rain * 100), round(r.wind, 1), "normal"))

    # Validation des volumes avant chargement
    if not cities or len(rows) != len(cities) * 381:
        con.close()
        raise RuntimeError("Volume meteo incomplet")

    keys = {(r[0], r[1], r[6]) for r in rows}

    if len(keys) != len(rows):
        con.close()
        raise RuntimeError("Doublons dans les donnees meteo")

    # Chargement transactionnel
    con.execute("BEGIN TRANSACTION")

    try:
        con.execute("DELETE FROM fact_weather")

        con.executemany(
            "INSERT INTO fact_weather VALUES (?,?,?,?,?,?,?,?,?)",
            [r + (SOURCE, False) for r in rows]
        )

        con.execute("""
            INSERT OR REPLACE INTO dim_source
            (source_id, description, url, license,
             downloaded_on, is_simulated)
            VALUES (?,?,?,?,?,?)
        """, [
            SOURCE,
            "Open-Meteo : previsions et archive (normales 2016-2025)",
            "https://open-meteo.com/",
            "CC BY 4.0 (usage non commercial)",
            date.today(),
            False
        ])

        con.execute("COMMIT")

    except Exception:
        con.execute("ROLLBACK")
        con.close()
        raise

    print(con.execute("""SELECT c.city_name, w.kind, COUNT(*) n, MIN(w.date), MAX(w.date)
                         FROM fact_weather w JOIN dim_city c USING (city_id)
                         GROUP BY 1, 2 ORDER BY 1, 2""").fetchall())
    print(con.execute("""SELECT * FROM fact_weather WHERE city_id = 2 AND date = '2026-12-20'""").fetchall())
    con.close()


if __name__ == "__main__":
    main()
