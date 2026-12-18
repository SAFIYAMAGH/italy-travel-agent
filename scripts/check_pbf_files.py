"""Verification de l'integrite des extraits OSM PBF."""

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "docs/osm_pbf_manifest.json"

EXPECTED = {
    "rome": "data/raw/osm_pbf/lazio.osm.pbf",
    "florence": "data/raw/osm_pbf/toscana.osm.pbf",
    "milan": "data/raw/osm_pbf/lombardia.osm.pbf"
}


def main():

    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))

    if len(entries) != 3:
        raise ValueError("Nombre de fichiers incorrect")

    if {e["city"] for e in entries} != set(EXPECTED):
        raise ValueError("Couverture des villes incorrecte")

    for entry in entries:

        city = entry["city"]

        if entry["file"] != EXPECTED[city]:
            raise ValueError(f"Chemin inattendu : {city}")

        path = ROOT / entry["file"]

        if not path.is_file():
            raise FileNotFoundError(path)

        if path.stat().st_size != entry["size_bytes"]:
            raise ValueError(f"Taille incorrecte : {city}")

        with path.open("rb") as f:
            actual = hashlib.file_digest(f, "sha256").hexdigest()

        if actual != entry["sha256"]:
            raise ValueError(f"SHA-256 incorrect : {city}")

        print(f"[OK] {city} : taille et SHA-256 valides")

    print("CONTROLE PBF REUSSI : 3/3")


if __name__ == "__main__":
    main()
