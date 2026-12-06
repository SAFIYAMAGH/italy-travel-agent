"""Gestion de la tracabilite des fichiers bruts."""

import json
import hashlib
from datetime import date, datetime, timezone
from pathlib import Path


def read_manifest(path):
    path = Path(path)

    if not path.exists():
        return {}

    entries = json.loads(path.read_text(encoding="utf-8-sig"))

    return {
        (e["city"], e.get("kind")): e
        for e in entries
    }


def make_entry(city, kind, url, dest, reused, previous):
    previous = previous or {}

    with dest.open("rb") as f:
        checksum = hashlib.file_digest(f, "sha256").hexdigest()

    if reused:
        old_hash = previous.get("sha256")

        if old_hash and old_hash != checksum:
            raise RuntimeError(f"Empreinte modifiee : {dest}")

        source_url = previous.get("url")
        downloaded = previous.get("downloaded")

        confidence = previous.get(
            "date_confidence",
            "legacy_reported" if downloaded else "unknown"
        )

    else:
        source_url = url
        downloaded = date.today().isoformat()
        confidence = "recorded"

    entry = {
        "city": city,
        "url": source_url,
        "downloaded": downloaded,
        "date_confidence": confidence,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "status": "reused" if reused else "downloaded",
        "file": str(dest),
        "size_bytes": dest.stat().st_size,
        "sha256": checksum
    }

    if kind is not None:
        entry["kind"] = kind

    return entry


def write_manifest(path, entries):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    tmp = path.with_name(path.name + ".part")

    try:
        tmp.write_text(
            json.dumps(entries, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
        tmp.replace(path)

    finally:
        tmp.unlink(missing_ok=True)
