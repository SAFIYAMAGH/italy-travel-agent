import json
from datetime import date
from pathlib import Path

import requests

from sources import SOURCES

RAW = Path("data/raw/airbnb")


def download(url: str, dest: Path) -> None:
    if dest.exists():
        print("déjà là :", dest)
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(1024 * 1024):
                f.write(chunk)
    print("OK", dest, f"{dest.stat().st_size / 1e6:.1f} Mo")


def main() -> None:
    manifest = []
    for city, files in SOURCES.items():
        for kind, url in files.items():
            ext = ".geojson" if kind == "neighbourhoods" else ".csv.gz"
            dest = RAW / city / f"{kind}{ext}"
            download(url, dest)
            manifest.append({"city": city, "kind": kind, "url": url,
                             "downloaded": date.today().isoformat(),
                             "file": str(dest)})
    Path("docs/raw_manifest.json").write_text(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
