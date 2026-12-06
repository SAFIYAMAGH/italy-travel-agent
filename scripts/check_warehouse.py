"""Controle qualite global du Data Warehouse."""

from pathlib import Path
import duckdb

DB = Path(__file__).resolve().parent.parent / "data" / "warehouse.duckdb"

con = duckdb.connect(str(DB), read_only=True)

try:
    tables = con.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'main'
          AND table_type = 'BASE TABLE'
        ORDER BY table_name
    """).fetchall()

    print("=" * 65)
    print("1. VOLUMES DES TABLES")
    print("=" * 65)

    schemas = {}

    for (table,) in tables:
        count = con.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        schemas[table] = {
            row[0] for row in con.execute(
                f"DESCRIBE {table}"
            ).fetchall()
        }

        print(f"{table:30s} {count:>10,}")

    print("\nNombre de tables :", len(tables))

    print("\n" + "=" * 65)
    print("2. UNICITE DES IDENTIFIANTS")
    print("=" * 65)

    keys = {
        "dim_city": "city_id",
        "dim_date": "date_id",
        "dim_neighbourhood": "neighbourhood_id",
        "dim_source": "source_id",
        "dim_poi": "poi_id",
        "fact_activity_price": "activity_id",
        "fact_flight_price": "flight_id"
    }

    for table, key in keys.items():
        errors = con.execute(f"""
            SELECT COUNT(*) - COUNT(DISTINCT {key})
            FROM {table}
        """).fetchone()[0]

        print(f"{table:30s} anomalies = {errors}")

    print("\n" + "=" * 65)
    print("3. INTEGRITE DES RELATIONS")
    print("=" * 65)

    for table, columns in schemas.items():

        if "city_id" in columns and table != "dim_city":
            errors = con.execute(f"""
                SELECT COUNT(*)
                FROM {table} t
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM dim_city c
                    WHERE c.city_id = t.city_id
                )
            """).fetchone()[0]

            print(f"{table:30s} villes invalides = {errors}")

        if "source_id" in columns and table != "dim_source":
            errors = con.execute(f"""
                SELECT COUNT(*)
                FROM {table} t
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM dim_source s
                    WHERE s.source_id = t.source_id
                )
            """).fetchone()[0]

            print(f"{table:30s} sources invalides = {errors}")

    print("\n" + "=" * 65)
    print("4. COUVERTURE TARIFAIRE")
    print("=" * 65)

    print(con.execute("""
        SELECT c.city_name, COUNT(a.activity_id) AS tarifs
        FROM dim_city c
        LEFT JOIN fact_activity_price a USING(city_id)
        GROUP BY c.city_name
        ORDER BY c.city_name
    """).df().to_string(index=False))

    print("\nControle termine.")

finally:
    con.close()
