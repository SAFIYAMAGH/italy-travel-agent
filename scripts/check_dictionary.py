import re
from pathlib import Path

import duckdb

md = Path("docs/data_dictionary.md").read_text(encoding="utf-8-sig")
sections = {m.group(1): m.group(2)
            for m in re.finditer(r"^### (\w+)\n(.*?)(?=^#{2,3} |\Z)", md, re.S | re.M)}

con = duckdb.connect("data/warehouse.duckdb", read_only=True)
tables = [t for (t,) in con.execute("SHOW TABLES").fetchall()]
problems = 0
for t in tables:
    if t not in sections:
        print("MANQUE dans le dictionnaire : table", t)
        problems += 1
        continue
    cols = [c[0] for c in con.execute(f"DESCRIBE {t}").fetchall()]
    for c in cols:
        if f"`{c}`" not in sections[t]:
            print(f"MANQUE dans le dictionnaire : {t}.{c}")
            problems += 1
    documented = re.findall(r"^\| `(\w+)` \|", sections[t], re.M)
    for c in documented:
        if c not in cols:
            print(f"EN TROP dans le dictionnaire : {t}.{c}")
            problems += 1
for t in sections:
    if t not in tables:
        print("EN TROP dans le dictionnaire : table", t)
        problems += 1
print(f"{len(tables)} tables comparées, {problems} écart(s).")
