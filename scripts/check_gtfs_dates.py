"""SM-08 (etape 1) : validite des flux GTFS pour un sejour le 20 decembre 2026."""
import csv
import io
import zipfile
from pathlib import Path

TARGET = "20261220"


def read(z, name):
    if name not in z.namelist():
        return []
    with z.open(name) as f:
        return list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")))


for city in ["rome", "florence", "milan"]:
    path = Path(f"data/raw/gtfs/{city}/gtfs.zip")
    with zipfile.ZipFile(path) as z:
        starts, ends = [], []
        for r in read(z, "calendar.txt"):
            starts.append(r["start_date"]); ends.append(r["end_date"])
        dates = [r["date"] for r in read(z, "calendar_dates.txt")]
        if dates:
            starts.append(min(dates)); ends.append(max(dates))
        n_stops = len(read(z, "stops.txt"))
    if not ends:
        print(f"{city:<9} {n_stops} arrets, aucune date de service trouvee")
        continue
    ok = min(starts) <= TARGET <= max(ends)
    print(f"{city:<9} {n_stops} arrets, service du {min(starts)} au {max(ends)} -> "
          f"{'VALIDE' if ok else 'NON VALIDE'} le 20 dec. 2026")
