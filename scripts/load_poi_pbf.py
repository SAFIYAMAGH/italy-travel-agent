"""Chargement local des POI OpenStreetMap depuis les fichiers PBF."""

import math
from datetime import date
from pathlib import Path

import duckdb
import osmium
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data/warehouse.duckdb"
PBF = ROOT / "data/raw/osm_pbf"

MAX_KM = 25
SOURCE = "openstreetmap"

CITIES = {
    1: ("rome", "lazio"),
    2: ("florence", "toscana"),
    3: ("milan", "lombardia"),
}

COLUMNS = [
    "poi_id", "city_id", "name", "category",
    "subtype", "lat", "lon", "dist_center_km",
    "address", "website", "source_id", "is_simulated"
]


def haversine(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)

    a = (
        math.sin(dp / 2) ** 2
        + math.cos(p1) * math.cos(p2)
        * math.sin(dl / 2) ** 2
    )

    return 6371 * 2 * math.asin(math.sqrt(min(1.0, a)))


def classify(tags):
    amenity = tags.get("amenity", "")
    tourism = tags.get("tourism", "")
    historic = tags.get("historic", "")

    if amenity in ("restaurant", "cafe"):
        return amenity, tags.get("cuisine", "")

    if tourism in ("museum", "gallery"):
        return "museum", tourism

    if tourism == "attraction":
        return "attraction", ""

    if historic in (
        "monument", "castle", "archaeological_site",
        "ruins", "memorial"
    ):
        return "historic", historic

    return None, ""


def geometry_center(nodes):
    points = []

    for node in nodes:
        if not node.location.valid():
            return None

        points.append((node.location.lat, node.location.lon))

    if not points:
        return None

    lats, lons = zip(*points)

    return (
        (min(lats) + max(lats)) / 2,
        (min(lons) + max(lons)) / 2
    )


class POIReader(osmium.SimpleHandler):

    def __init__(self, city_id, prefix, center):
        super().__init__()
        self.city_id = city_id
        self.prefix = prefix
        self.center = center
        self.rows = []

    def is_candidate(self, tags):
        category, _ = classify(tags)
        return bool(category and tags.get("name", "").strip())

    def add(self, tags, kind, osm_id, coords):

        if coords is None:
            return

        lat, lon = coords
        category, subtype = classify(tags)
        name = tags.get("name", "").strip()

        if not name or category is None:
            return

        if not (
            math.isfinite(lat)
            and math.isfinite(lon)
            and -90 <= lat <= 90
            and -180 <= lon <= 180
        ):
            return

        distance = haversine(lat, lon, *self.center)

        if distance > MAX_KM:
            return

        address = " ".join([
            tags.get("addr:street", ""),
            tags.get("addr:housenumber", "")
        ]).strip()

        self.rows.append({
            "poi_id": f"{self.prefix}_{kind}_{osm_id}",
            "city_id": self.city_id,
            "name": name[:200],
            "category": category,
            "subtype": subtype,
            "lat": lat,
            "lon": lon,
            "dist_center_km": round(distance, 2),
            "address": address,
            "website": tags.get(
                "website", tags.get("contact:website", "")
            ),
            "source_id": SOURCE,
            "is_simulated": False
        })

    def node(self, obj):
        if self.is_candidate(obj.tags) and obj.location.valid():
            self.add(
                obj.tags, "node", obj.id,
                (obj.location.lat, obj.location.lon)
            )

    def way(self, obj):
        if self.is_candidate(obj.tags):
            self.add(
                obj.tags, "way", obj.id,
                geometry_center(obj.nodes)
            )

    def area(self, obj):
        if obj.from_way() or not self.is_candidate(obj.tags):
            return

        nodes = (
            node
            for ring in obj.outer_rings()
            for node in ring
        )

        self.add(
            obj.tags, "relation", obj.orig_id(),
            geometry_center(nodes)
        )


def main():

    with duckdb.connect(str(DB), read_only=True) as con:
        centers = {
            row[0]: (row[1], row[2])
            for row in con.execute("""
                SELECT city_id, center_lat, center_lon
                FROM dim_city
            """).fetchall()
        }

    all_rows = []

    for city_id, (prefix, region) in CITIES.items():

        path = PBF / f"{region}.osm.pbf"

        if not path.is_file():
            raise FileNotFoundError(path)

        print(f"\nExtraction de {prefix}...", flush=True)

        reader = POIReader(
            city_id, prefix, centers[city_id]
        )

        reader.apply_file(
            path.relative_to(ROOT).as_posix(),
            locations=True,
            idx="flex_mem"
        )

        if not reader.rows:
            raise RuntimeError(f"Aucun POI pour {prefix}")

        print(f"{prefix} : {len(reader.rows)} POI")

        all_rows.extend(reader.rows)
        del reader

    poi = pd.DataFrame(all_rows, columns=COLUMNS)

    poi = poi.drop_duplicates("poi_id")
    poi = poi.sort_values(
        ["city_id", "category", "name"]
    ).reset_index(drop=True)

    if set(poi["city_id"]) != set(CITIES):
        raise RuntimeError("Couverture des villes incomplete")

    if poi["poi_id"].duplicated().any():
        raise RuntimeError("Identifiants dupliques")

    if poi["dist_center_km"].gt(MAX_KM).any():
        raise RuntimeError("POI hors zone")

    if poi[["lat", "lon"]].isna().any().any():
        raise RuntimeError("Coordonnees manquantes")

    with duckdb.connect(str(DB)) as con:

        con.register("poi_df", poi)

        con.execute("BEGIN TRANSACTION")

        try:
            con.execute("""
                INSERT OR REPLACE INTO dim_source
                VALUES (?, ?, ?, ?, ?, ?)
            """, [
                SOURCE,
                "OpenStreetMap : extraits PBF regionaux",
                "https://download.openstreetmap.fr/extracts/europe/italy/",
                "ODbL",
                date.today(),
                False
            ])

            con.execute("DELETE FROM dim_poi")

            con.execute("""
                INSERT INTO dim_poi
                SELECT * FROM poi_df
            """)

            con.execute("COMMIT")

        except Exception:
            con.execute("ROLLBACK")
            raise

        result = con.execute("""
            SELECT
                c.city_name,
                p.category,
                COUNT(*) AS nombre
            FROM dim_poi p
            JOIN dim_city c USING(city_id)
            GROUP BY 1, 2
            ORDER BY 1, 2
        """).df()

        print("\nREPARTITION DES POI")
        print(result.to_string(index=False))

    print("\nTotal des POI :", len(poi))
    print("Chargement PBF termine avec succes.")


if __name__ == "__main__":
    main()
