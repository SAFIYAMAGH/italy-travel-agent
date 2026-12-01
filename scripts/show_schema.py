import duckdb

con = duckdb.connect("data/warehouse.duckdb", read_only=True)
for (t,) in con.execute("SHOW TABLES").fetchall():
    n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"\n{t}  ({n} lignes)")
    for col, typ, *_ in con.execute(f"DESCRIBE {t}").fetchall():
        print(f"   {col:<22} {typ}")
