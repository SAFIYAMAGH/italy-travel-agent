import re
from collections import defaultdict
import requests

URL = "https://insideairbnb.com/get-the-data/"
CITIES = ["rome", "florence", "milan"]
FILES = ["listings.csv.gz", "calendar.csv.gz", "reviews.csv.gz", "neighbourhoods.geojson"]
KINDS = {"listings.csv.gz": "listings", "calendar.csv.gz": "calendar",
         "reviews.csv.gz": "reviews", "neighbourhoods.geojson": "neighbourhoods"}

html = requests.get(URL, timeout=60, headers={"User-Agent": "Mozilla/5.0"}).text
pat = re.compile(
    r"https://data\.insideairbnb\.com/italy/[^/\"'\s)]+/(rome|florence|milan)/"
    r"(\d{4}-\d{2}-\d{2})/(?:data|visualisations)/"
    r"(listings\.csv\.gz|calendar\.csv\.gz|reviews\.csv\.gz|neighbourhoods\.geojson)")

found = defaultdict(dict)  # ville -> date -> {fichier: url}
for m in pat.finditer(html):
    city, day, fname = m.group(1), m.group(2), m.group(3)
    found[city].setdefault(day, {})[fname] = m.group(0)

out = ["SOURCES = {"]
for city in CITIES:
    complete = [d for d, f in found[city].items() if len(f) == 4]
    if not complete:
        raise SystemExit(f"Aucun jeu complet trouvé pour {city} : "
                         "la page est peut-être chargée par JavaScript, voir plan B.")
    day = max(complete)
    print(city, "->", day)
    out.append(f'    "{city}": {{')
    for fname in FILES:
        out.append(f'        "{KINDS[fname]}": "{found[city][day][fname]}",')
    out.append("    },")
out.append("}")

open("scripts/sources.py", "w", encoding="utf-8").write("\n".join(out) + "\n")
print("scripts/sources.py écrit.")
