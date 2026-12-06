from datetime import date, timedelta
from pathlib import Path

import duckdb
import holidays

DB = Path(__file__).resolve().parent.parent / "data" / "warehouse.duckdb"

START_DATE = date(2026, 1, 1)
END_DATE = date(2027, 12, 31)


def get_season(month):
    if month in (12, 1, 2):
        return "Winter"
    elif month in (3, 4, 5):
        return "Spring"
    elif month in (6, 7, 8):
        return "Summer"
    return "Autumn"


def main():
    italian_holidays = holidays.country_holidays(
        "IT", years=[2026, 2027]
    )

    rows = []
    current = START_DATE

    while current <= END_DATE:
        rows.append((
            current,
            current.year,
            current.month,
            current.isoweekday(),
            get_season(current.month),
            current in italian_holidays
        ))
        current += timedelta(days=1)

    con = duckdb.connect(str(DB))

    try:
        con.executemany("""
            INSERT OR REPLACE INTO dim_date
            (date_id, year, month, dow, season, is_holiday)
            VALUES (?, ?, ?, ?, ?, ?)
        """, rows)

        print("Chargement de dim_date termine.")

        print(con.execute("""
            SELECT
                COUNT(*) AS total_dates,
                MIN(date_id) AS premiere_date,
                MAX(date_id) AS derniere_date,
                COUNT(*) FILTER (WHERE is_holiday)
                    AS jours_feries
            FROM dim_date
        """).df().to_string(index=False))

        print("\nRepartition par saison :")

        print(con.execute("""
            SELECT season, COUNT(*) AS nombre_jours
            FROM dim_date
            GROUP BY season
            ORDER BY season
        """).df().to_string(index=False))

    finally:
        con.close()


if __name__ == "__main__":
    main()
