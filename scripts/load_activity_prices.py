"""SM-06 / SM-07 : charge les tarifs d'entree releves a la main et la taxe de sejour.
Entrees : data/activity_prices_fm.csv, data/tourist_tax_fm.csv. Lignes sans prix ignorees."""
import re
import unicodedata
from datetime import date

import duckdb
import pandas as pd

DB = "data/warehouse.duckdb"
SOURCE = "official_site"
PREFIX = {1: "rome", 2: "florence", 3: "milan"}


def slug(text):
    s = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def check_common(df, label, price_col, max_price):
    """Renvoie (lignes valides, problemes). Une ligne sans prix est ignoree, pas une erreur."""
    problems, keep = [], []
    for i, r in df.iterrows():
        where = f"{label} ligne {i + 2}"
        if pd.isna(r[price_col]):
            problems.append(f"{where} : prix absent, ligne ignoree")
            continue
        if not (0 <= float(r[price_col]) <= max_price):
            problems.append(f"{where} : prix hors plage ({r[price_col]})")
            continue
        if pd.isna(r["url"]) or not str(r["url"]).startswith("http"):
            problems.append(f"{where} : URL absente ou invalide")
            continue
        if pd.isna(pd.to_datetime(r["price_date"], errors="coerce")):
            problems.append(f"{where} : date invalide (format 2026-12-01)")
            continue
        keep.append(i)
    return df.loc[keep].copy(), problems


con = duckdb.connect(DB)

con.execute("""CREATE TABLE IF NOT EXISTS fact_tourist_tax (
    city_id INTEGER,
    tax_per_night_eur DOUBLE,
    url VARCHAR,
    price_date DATE,
    note VARCHAR,
    source_id VARCHAR,
    is_simulated BOOLEAN,
    valid_from DATE,
    valid_to DATE
)""")

# ---- activites
act = pd.read_csv("data/activity_prices_fm.csv", encoding="utf-8-sig")
act, probs = check_common(act, "activites", "price_eur", 200)
act["indoor"] = act["indoor"].astype(str).str.lower().isin(["true", "1", "oui"])
act["activity_id"] = [f"{PREFIX[c]}_{slug(n)}" for c, n in zip(act.city_id, act.name)]
act["price_date"] = pd.to_datetime(act["price_date"]).dt.date
act["source_id"], act["is_simulated"] = SOURCE, False
out = act[["activity_id", "city_id", "name", "price_eur", "indoor", "url",
           "price_date", "source_id", "is_simulated"]]
if len(out):
    con.register("out_df", out)
    con.execute("DELETE FROM fact_activity_price WHERE city_id IN (SELECT DISTINCT city_id FROM out_df)")
    con.execute("INSERT INTO fact_activity_price SELECT * FROM out_df")


# ---- taxe de sejour

tax = pd.read_csv(
    "data/tourist_tax_fm.csv",
    encoding="utf-8-sig"
)

tax, probs_t = check_common(
    tax, "taxe", "tax_per_night_eur", 20
)

if probs_t or tax.empty:
    raise ValueError(f"Tarifs invalides : {probs_t}")

required = {"valid_from", "valid_to"}

if not required.issubset(tax.columns):
    raise ValueError("Colonnes temporelles manquantes")

tax["price_date"] = pd.to_datetime(
    tax["price_date"]
).dt.date

tax["valid_from"] = pd.to_datetime(
    tax["valid_from"], errors="raise"
).dt.date

tax["valid_to"] = pd.to_datetime(
    tax["valid_to"], errors="raise"
).dt.date

tax["source_id"] = SOURCE
tax["is_simulated"] = False

# Verification des dates de debut
if tax["valid_from"].isna().any():
    raise ValueError("Date de debut manquante")

# Verification de la couverture des trois villes
if set(tax["city_id"]) != {1, 2, 3}:
    raise ValueError("Couverture des villes invalide")

# Verification des periodes
for city_id, group in tax.groupby("city_id"):
    group = group.sort_values("valid_from")
    previous = None

    for row in group.itertuples(index=False):

        if pd.notna(row.valid_to):
            if row.valid_to < row.valid_from:
                raise ValueError(
                    f"Periode invalide : ville {city_id}"
                )

        if previous is not None:
            if (
                pd.isna(previous.valid_to)
                or row.valid_from <= previous.valid_to
            ):
                raise ValueError(
                    f"Chevauchement : ville {city_id}"
                )

        previous = row

# Chargement dans DuckDB
columns = [
    "city_id",
    "tax_per_night_eur",
    "url",
    "price_date",
    "note",
    "source_id",
    "is_simulated",
    "valid_from",
    "valid_to"
]

con.register("tax_df", tax[columns])

con.execute("BEGIN TRANSACTION")

try:
    con.execute("""
        DELETE FROM fact_tourist_tax
        WHERE city_id IN (
            SELECT DISTINCT city_id FROM tax_df
        )
    """)

    con.execute("""
        INSERT INTO fact_tourist_tax (
            city_id,
            tax_per_night_eur,
            url,
            price_date,
            note,
            source_id,
            is_simulated,
            valid_from,
            valid_to
        )
        SELECT
            city_id,
            tax_per_night_eur,
            url,
            price_date,
            note,
            source_id,
            is_simulated,
            valid_from,
            valid_to
        FROM tax_df
    """)

    con.execute("COMMIT")

except Exception:
    con.execute("ROLLBACK")
    raise


# ---- source
con.execute("DELETE FROM dim_source WHERE source_id = ?", [SOURCE])
con.execute("""INSERT INTO dim_source (source_id, description, url, license, downloaded_on, is_simulated)
               VALUES (?,?,?,?,?,?)""",
            [SOURCE, "Tarifs d'entree et taxe de sejour releves a la main sur les sites officiels",
             None, "Releve manuel (URL et date par ligne)", date.today(), False])

for p in probs + probs_t:
    print("A CORRIGER :", p)
print(con.execute("""SELECT c.city_name, COUNT(*) n_tarifs,
                            SUM(CASE WHEN indoor THEN 1 ELSE 0 END) interieur
                     FROM fact_activity_price a JOIN dim_city c USING (city_id)
                     GROUP BY 1 ORDER BY 1""").fetchall())
print(con.execute("SELECT * FROM fact_tourist_tax").fetchall())
con.close()
