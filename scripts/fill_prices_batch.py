"""Remplit data/activity_prices_fm.csv a partir de data/prices_batch.txt (une ligne par attraction).

Format d'une ligne :  Nom exact | prix | adresse de la page officielle | date (facultative)
Les lignes sans prix sont ignorees ; les lignes qui commencent par # aussi.
Apres lancement, relancer scripts/load_activity_prices.py pour charger dans l'entrepot."""
import csv
from datetime import date
from pathlib import Path

CSV_PATH = Path("data/activity_prices_fm.csv")
BATCH = Path("data/prices_batch.txt")

with CSV_PATH.open(encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    fields = reader.fieldnames
    rows = list(reader)
by_name = {r["name"].strip().lower(): r for r in rows}

done, skipped, errors = 0, 0, []
for n, line in enumerate(BATCH.read_text(encoding="utf-8-sig").splitlines(), 1):
    line = line.strip()
    if not line or line.startswith("#"):
        continue
    parts = [p.strip() for p in line.split("|")]
    name, price = parts[0], parts[1] if len(parts) > 1 else ""
    url = parts[2] if len(parts) > 2 else ""
    when = parts[3] if len(parts) > 3 and parts[3] else date.today().isoformat()
    if not price:
        skipped += 1
        continue
    row = by_name.get(name.lower())
    if row is None:
        errors.append(f"ligne {n} : nom inconnu '{name}'")
        continue
    try:
        value = float(price.replace(",", "."))
        assert 0 <= value <= 200
    except (ValueError, AssertionError):
        errors.append(f"ligne {n} : prix invalide '{price}' ({name})")
        continue
    if not url.startswith("http"):
        errors.append(f"ligne {n} : adresse absente ou invalide ({name})")
        continue
    row["price_eur"] = f"{value:g}"
    row["url"], row["price_date"] = url, when
    done += 1

with CSV_PATH.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

filled = sum(1 for r in rows if r["price_eur"].strip())
print(f"{done} prix ecrits, {skipped} lignes sans prix ignorees, {len(errors)} erreur(s)")
for e in errors:
    print("A CORRIGER :", e)
print(f"Total dans le CSV : {filled} prix sur {len(rows)} attractions")
