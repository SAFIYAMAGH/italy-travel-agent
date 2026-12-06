"""EK-06 : lieux (restaurants, cafes, musees, sites touristiques, monuments) depuis OpenStreetMap (Overpass, ODbL).
Remplit dim_poi pour Rome, Florence et Milan."""
import json
from pathlib import Path
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from datetime import date

import duckdb
import numpy as np
import pandas as pd

DB = "data/warehouse.duckdb"
MAX_KM = 25
PREFIX = {1: "rome", 2: "florence", 3: "milan"}
OSM_NAME = {1: "Roma", 2: "Firenze", 3: "Milano"}
OVERPASS = "https://overpass-api.de/api/interpreter"
SOURCE = "openstreetmap"


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = (np.sin((p2 - p1) / 2) ** 2
         + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2)
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


MIRRORS = ["https://overpass-api.de/api/interpreter",
           "https://overpass.kumi.systems/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]


def overpass(city_name):
    cache = Path(f"data/raw/osm_{city_name}.json")
    if cache.exists():
        print("  (fichier deja telecharge :", cache, ")")
        return json.loads(cache.read_text(encoding="utf-8"))
    query = f"""[out:json][timeout:180];
area["name"="{city_name}"]["boundary"="administrative"]["admin_level"="8"]->.a;
(
  nwr(area.a)["amenity"~"^(restaurant|cafe)$"]["name"];
  nwr(area.a)["tourism"~"^(museum|gallery|attraction)$"]["name"];
  nwr(area.a)["historic"~"^(monument|castle|archaeological_site|ruins|memorial)$"]["name"];
);
out center tags;"""
    data = urllib.parse.urlencode({"data": query}).encode()
    for round_ in range(2):
        for url in MIRRORS:
            req = urllib.request.Request(url, data=data,
                                         headers={"User-Agent": "italy-travel-agent-student-project"})
            try:
                with urllib.request.urlopen(req, timeout=240) as r:
                    els = json.load(r)["elements"]
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_text(json.dumps(els), encoding="utf-8")
                return els
            except Exception as e:
                print("  echec sur", url.split("/")[2], ":", e)
                time.sleep(5)
        print("  nouvelle tentative dans 30 s")
        time.sleep(30)
    return None


def category(tags):
    if tags.get("amenity") in ("restaurant", "cafe"):
        return tags["amenity"], tags.get("cuisine", "")
    if tags.get("tourism") in ("museum", "gallery"):
        return "museum", tags["tourism"]
    if tags.get("tourism") == "attraction":
        return "attraction", ""
    if "historic" in tags:
        return "historic", tags["historic"]
    return None, ""


con = duckdb.connect(DB)
centers = {r[0]: (r[1], r[2]) for r in con.execute(
    "SELECT city_id, center_lat, center_lon FROM dim_city").fetchall()}

rows = []
for cid, osm_name in OSM_NAME.items():
    print("Overpass :", osm_name)
    els = overpass(osm_name)
    if els is None:
        raise SystemExit(f"ECHEC Overpass pour {osm_name} : relancez dans quelques minutes")
    n = 0
    for e in els:
        t = e.get("tags", {})
        lat = e.get("lat") or (e.get("center") or {}).get("lat")
        lon = e.get("lon") or (e.get("center") or {}).get("lon")
        cat, sub = category(t)
        if lat is None or lon is None or cat is None:
            continue
        rows.append({"city_id": cid, "name": t["name"].strip()[:200], "category": cat, "subtype": sub,
                     "lat": lat, "lon": lon,
                     "address": (t.get("addr:street", "") + " " + t.get("addr:housenumber", "")).strip(),
                     "website": t.get("website", "")})
        n += 1
    print(f"  {n} lieux")

poi = pd.DataFrame(rows)
poi["dist_center_km"] = [haversine_km(la, lo, *centers[c]) for la, lo, c in zip(poi.lat, poi.lon, poi.city_id)]
before = len(poi)
poi = poi[poi.dist_center_km <= MAX_KM].copy()
poi["dist_center_km"] = poi["dist_center_km"].round(2)
poi["name_key"] = poi["name"].str.lower()
poi = poi.drop_duplicates(["city_id", "category", "name_key"]).drop(columns="name_key")
poi = poi.sort_values(["city_id", "category", "name"]).reset_index(drop=True)
poi["poi_id"] = [f"{PREFIX[c]}_{cat}_{i:05d}" for i, (c, cat) in enumerate(zip(poi.city_id, poi.category))]
poi["source_id"], poi["is_simulated"] = SOURCE, False
print(f"Nettoyage : {before} -> {len(poi)} lieux (hors 25 km du centre et doublons ecartes)")

con.execute("""CREATE TABLE IF NOT EXISTS dim_poi (
    poi_id VARCHAR, city_id INTEGER, name VARCHAR, category VARCHAR, subtype VARCHAR,
    lat DOUBLE, lon DOUBLE, dist_center_km DOUBLE, address VARCHAR, website VARCHAR,
    source_id VARCHAR, is_simulated BOOLEAN)""")
con.execute("DELETE FROM dim_poi")
con.register("poi_df", poi[["poi_id", "city_id", "name", "category", "subtype", "lat", "lon",
                            "dist_center_km", "address", "website", "source_id", "is_simulated"]])
con.execute("INSERT INTO dim_poi SELECT * FROM poi_df")
con.execute("DELETE FROM dim_source WHERE source_id = ?", [SOURCE])
con.execute("""INSERT INTO dim_source (source_id, description, url, license, downloaded_on, is_simulated)
               VALUES (?,?,?,?,?,?)""",
            [SOURCE, "OpenStreetMap via Overpass : restaurants, cafes, musees, sites touristiques, monuments",
             "https://www.openstreetmap.org/copyright", "ODbL", date.today(), False])

print(con.execute("""SELECT c.city_name, p.category, COUNT(*) n
                     FROM dim_poi p JOIN dim_city c USING (city_id)
                     GROUP BY 1, 2 ORDER BY 1, 2""").fetchall())
con.close()
