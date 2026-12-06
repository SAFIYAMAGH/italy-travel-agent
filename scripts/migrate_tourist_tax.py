"""Migration temporelle de fact_tourist_tax."""

from pathlib import Path
import duckdb

DB = Path(__file__).resolve().parent.parent / "data" / "warehouse.duckdb"

con = duckdb.connect(str(DB))

try:
    con.execute("BEGIN TRANSACTION")

    con.execute("""
        ALTER TABLE fact_tourist_tax
        ADD COLUMN IF NOT EXISTS valid_from DATE
    """)

    con.execute("""
        ALTER TABLE fact_tourist_tax
        ADD COLUMN IF NOT EXISTS valid_to DATE
    """)

    con.execute("""
        UPDATE fact_tourist_tax
        SET valid_from = DATE '2026-01-01'
        WHERE city_id IN (1, 2, 3)
          AND valid_from IS NULL
    """)

    con.execute("""
        UPDATE fact_tourist_tax
        SET valid_to = DATE '2026-12-31'
        WHERE city_id = 3
          AND tax_per_night_eur = 9.5
    """)

    con.execute("COMMIT")

    print("Migration terminee avec succes.")

    print(con.execute("""
        SELECT
            c.city_name,
            t.tax_per_night_eur,
            t.valid_from,
            t.valid_to
        FROM fact_tourist_tax t
        JOIN dim_city c USING(city_id)
        ORDER BY c.city_name, t.valid_from
    """).df().to_string(index=False))

except Exception:
    con.execute("ROLLBACK")
    raise

finally:
    con.close()
