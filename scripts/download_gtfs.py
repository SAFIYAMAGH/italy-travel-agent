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


def main() -> None:
    manifest = []
    for city, urls in GTFS.items():
        dest = RAW / city / "gtfs.zip"
        used = None
        if dest.exists() and not FORCE:
            print("déjà là :", dest)
            used = urls[0]
        else:
            for url in urls:
                try:
                    download(url, dest)
                    used = url
                    break
                except Exception as e:
                    print("  échec", city, url[:60], "->", e)
        if used is None:
            print("ERREUR", city, ": aucune URL n'a fonctionné")
            continue
        manifest.append({"city": city, "url": used,
                         "downloaded": date.today().isoformat(),
                         "file": str(dest)})
    Path("docs/gtfs_manifest.json").write_text(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
