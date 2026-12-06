import json
import sys
from datetime import date
from pathlib import Path

import requests

from gtfs_sources import GTFS

RAW = Path("data/raw/gtfs")
HEADERS = {"User-Agent": "Mozilla/5.0"}
FORCE = "--force" in sys.argv


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".part")
    with requests.get(url, stream=True, timeout=120, headers=HEADERS,
                      allow_redirects=True) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1024 * 1024):
                f.write(chunk)
    tmp.replace(dest)
    print("OK", dest, f"{dest.stat().st_size / 1e6:.1f} Mo")


from manifest_utils import read_manifest, make_entry, write_manifest

def main() -> None:
    manifest_path = Path("docs/gtfs_manifest.json")
    previous = read_manifest(manifest_path)
    manifest = []

    for city, urls in GTFS.items():

        dest = RAW / city / "gtfs.zip"
        reused = dest.exists() and not FORCE
        used = None

        if reused:
            print("Fichier local reutilise :", dest)

        else:
            for url in urls:
                try:
                    download(url, dest)
                    used = url
                    break
                except Exception as e:
                    print("Echec", city, url, e)

            if used is None:
                raise RuntimeError(
                    f"GTFS : aucune URL fonctionnelle pour {city}"
                )

        manifest.append(make_entry(
            city, None, used, dest, reused,
            previous.get((city, None))
        ))

    write_manifest(manifest_path, manifest)
    print("Manifeste GTFS :", len(manifest), "fichiers")


if __name__ == "__main__":
    main()
