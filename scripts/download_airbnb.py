import json
from datetime import date
from pathlib import Path

import requests

from sources import SOURCES

RAW = Path("data/raw/airbnb")


def download(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        print("Fichier local reutilise :", dest)
        return

    dest.parent.mkdir(parents=True, exist_ok=True)

    tmp = dest.with_name(dest.name + ".part")

    try:
        with requests.get(
            url, stream=True, timeout=120
        ) as r:
            r.raise_for_status()

            with open(tmp, "wb") as f:
                for chunk in r.iter_content(1024 * 1024):
                    if chunk:
                        f.write(chunk)

        if tmp.stat().st_size == 0:
            raise RuntimeError("Fichier telecharge vide")

        tmp.replace(dest)

        print(
            "OK", dest,
            f"{dest.stat().st_size / 1e6:.1f} Mo"
        )

    finally:
        tmp.unlink(missing_ok=True)


from manifest_utils import read_manifest, make_entry, write_manifest

def main() -> None:
    manifest_path = Path("docs/raw_manifest.json")
    previous = read_manifest(manifest_path)
    manifest = []

    for city, files in SOURCES.items():
        for kind, url in files.items():

            ext = ".geojson" if kind == "neighbourhoods" else ".csv.gz"
            dest = RAW / city / f"{kind}{ext}"

            reused = dest.exists() and dest.stat().st_size > 0

            download(url, dest)

            manifest.append(make_entry(
                city, kind, url, dest, reused,
                previous.get((city, kind))
            ))

    write_manifest(manifest_path, manifest)
    print("Manifeste Airbnb :", len(manifest), "fichiers")


if __name__ == "__main__":
    main()
