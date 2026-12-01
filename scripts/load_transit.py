"""SM-08 : temps de trajet quartier -> sites majeurs (methode haversine, documentee).
minutes = min(marche, transport) sur la distance a vol d'oiseau x 1.3."""
from datetime import date

import duckdb
import numpy as np
import pandas as pd

DB = "data/warehouse.duckdb"
SOURCE = "haversine_v1"
DETOUR, WALK_KMH, TRANSIT_KMH, ACCESS_MIN = 1.3, 5.0, 18.0, 8.0


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = (np.sin((p2 - p1) / 2) ** 2
         + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2)
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


con = duckdb.connect(DB)
nb = con.execute("""
    SELECT n.neighbourhood_id, n.city_id, AVG(l.lat) AS nlat, AVG(l.lon) AS nlon
    FROM dim_neighbourhood n JOIN fact_listing_price l ON l.neighbourhood_id = n.neighbourhood_id
    GROUP BY 1, 2""").df()
poi = pd.read_csv("data/poi_major.csv")

df = nb.merge(poi, on="city_id")
d = haversine_km(df.nlat, df.nlon, df.lat, df.lon) * DETOUR
walk = d / WALK_KMH * 60
transit = ACCESS_MIN + d / TRANSIT_KMH * 60
df["minutes"] = np.round(np.minimum(walk, transit), 0)
df["method"] = "haversine"
df["source_id"] = SOURCE
df["is_simulated"] = False

con.execute("DELETE FROM fact_transit_time")
con.execute("""INSERT INTO fact_transit_time
               SELECT city_id, neighbourhood_id, poi_id, minutes, method, source_id, is_simulated FROM df""")
con.execute("DELETE FROM dim_source WHERE source_id = ?", [SOURCE])
con.execute("""INSERT INTO dim_source (source_id, description, url, license, downloaded_on, is_simulated)
               VALUES (?,?,?,?,?,?)""",
            [SOURCE, "Temps de trajet estimes : distance Haversine x 1.3, marche 5 km/h ou transport 18 km/h + 8 min",
             None, "Calcul interne", date.today(), False])

print(con.execute("""SELECT c.city_name, COUNT(*) n, COUNT(DISTINCT t.neighbourhood_id) quartiers,
                            MIN(minutes) mini, ROUND(AVG(minutes)) moy, MAX(minutes) maxi
                     FROM fact_transit_time t JOIN dim_city c USING (city_id)
                     GROUP BY 1 ORDER BY 1""").fetchall())
con.close()
