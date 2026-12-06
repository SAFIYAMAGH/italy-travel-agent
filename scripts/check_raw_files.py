"""Validation des fichiers bruts Airbnb et GTFS."""

import gzip
import json
import zipfile
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"

CITIES = ["rome", "florence", "milan"]

passed = 0
failed = 0


def check_gzip(path):
    with gzip.open(path, "rb") as f:
        if not f.readline().strip():
            raise ValueError("Entete CSV absente")

        while f.read(1024 * 1024):
            pass


def check_geojson(path):
    with path.open(encoding="utf-8-sig") as f:
        data = json.load(f)

    if data.get("type") != "FeatureCollection":
        raise ValueError("GeoJSON invalide")

    if not data.get("features"):
        raise ValueError("GeoJSON vide")


def check_gtfs(path):
    with zipfile.ZipFile(path) as z:
        bad = z.testzip()

        if bad:
            raise ValueError(f"Archive corrompue : {bad}")

        names = {
            Path(name).name.lower()
            for name in z.namelist()
        }

        required = {
            "agency.txt",
            "stops.txt",
            "routes.txt",
            "trips.txt",
            "stop_times.txt"
        }

        if not required.issubset(names):
            raise ValueError(
                f"Fichiers GTFS absents : {required - names}"
            )

        if not names.intersection(
            {"calendar.txt", "calendar_dates.txt"}
        ):
            raise ValueError("Calendrier GTFS absent")


def check(path, validator):
    global passed, failed

    try:
        if not path.is_file():
            raise FileNotFoundError(path)

        if path.stat().st_size == 0:
            raise ValueError("Fichier vide")

        validator(path)

        passed += 1

        print("[OK]", path.relative_to(RAW))

    except Exception as e:
        failed += 1
        print("[ECHEC]", path, ":", e)


for city in CITIES:

    for kind in ["listings", "calendar", "reviews"]:
        check(
            RAW / "airbnb" / city / f"{kind}.csv.gz",
            check_gzip
        )

    check(
        RAW / "airbnb" / city / "neighbourhoods.geojson",
        check_geojson
    )

    check(
        RAW / "gtfs" / city / "gtfs.zip",
        check_gtfs
    )


print("\n" + "=" * 60)
print("BILAN DES FICHIERS BRUTS")
print("=" * 60)
print("Fichiers valides :", passed)
print("Fichiers invalides :", failed)
print("Total controles :", passed + failed)

raise SystemExit(1 if failed else 0)
