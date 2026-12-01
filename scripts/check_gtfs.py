import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

CENTERS = {"rome": (41.9028, 12.4964), "florence": (43.7731, 11.2560),
           "milan": (45.4642, 9.1900)}
TRIP_START, TRIP_END = 20261201, 20261231
MAX_KM = 30


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = (np.sin((p2 - p1) / 2) ** 2
         + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2)
    return 2 * 6371 * np.arcsin(np.sqrt(a))


def read(z, names, base):
    if base not in names:
        return None
    with z.open(names[base]) as f:
        return pd.read_csv(f, dtype=str, encoding="utf-8-sig")


for city, (clat, clon) in CENTERS.items():
    path = Path(f"data/raw/gtfs/{city}/gtfs.zip")
    print(f"\n=== {city} ===")
    if not path.exists():
        print("fichier absent :", path)
        continue
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        print("pas un zip valide (page HTML ou erreur ?)")
        continue
    names = {Path(n).name: n for n in z.namelist()}
    print("fichiers :", sorted(names))

    stops = read(z, names, "stops.txt")
    routes = read(z, names, "routes.txt")
    cal = read(z, names, "calendar.txt")
    cdt = read(z, names, "calendar_dates.txt")

    if routes is not None:
        print("lignes :", len(routes))
        if "route_type" in routes:
            print("types de ligne :", routes["route_type"].value_counts().to_dict())

    if stops is not None:
        lat = pd.to_numeric(stops["stop_lat"], errors="coerce")
        lon = pd.to_numeric(stops["stop_lon"], errors="coerce")
        d = haversine_km(lat, lon, clat, clon)
        print("arrêts :", len(stops),
              "| dans", MAX_KM, "km du centre :", round(float((d <= MAX_KM).mean()) * 100, 1), "%")

    dates = []
    if cal is not None:
        dates += pd.to_numeric(cal["start_date"], errors="coerce").dropna().tolist()
        dates += pd.to_numeric(cal["end_date"], errors="coerce").dropna().tolist()
    if cdt is not None:
        dates += pd.to_numeric(cdt["date"], errors="coerce").dropna().tolist()
    if dates:
        lo, hi = int(min(dates)), int(max(dates))
        ok = lo <= TRIP_START and hi >= TRIP_END
        print("validité :", lo, "->", hi,
              "| décembre 2026 couvert :", "OUI" if ok else "NON")
    else:
        print("aucune date trouvée")
