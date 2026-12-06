"""Controle de la validite des donnees du Data Warehouse."""

from pathlib import Path
import duckdb

DB = Path(__file__).resolve().parent.parent / "data" / "warehouse.duckdb"

checks = [
    (
        "Prix hebergements invalides",
        """SELECT COUNT(*) FROM fact_listing_price
           WHERE price_per_night IS NULL
              OR price_per_night <= 0"""
    ),
    (
        "Prix vols invalides",
        """SELECT COUNT(*) FROM fact_flight_price
           WHERE price_eur IS NULL OR price_eur <= 0"""
    ),
    (
        "Prix activites invalides",
        """SELECT COUNT(*) FROM fact_activity_price
           WHERE price_eur IS NULL OR price_eur < 0"""
    ),
    (
        "Taxes invalides",
        """SELECT COUNT(*) FROM fact_tourist_tax
           WHERE tax_per_night_eur IS NULL
              OR tax_per_night_eur < 0"""
    ),
    (
        "GPS hebergements invalides",
        """SELECT COUNT(*) FROM fact_listing_price
           WHERE lat IS NULL OR lon IS NULL
              OR lat NOT BETWEEN -90 AND 90
              OR lon NOT BETWEEN -180 AND 180"""
    ),
    (
        "GPS POI invalides",
        """SELECT COUNT(*) FROM dim_poi
           WHERE lat IS NULL OR lon IS NULL
              OR lat NOT BETWEEN -90 AND 90
              OR lon NOT BETWEEN -180 AND 180"""
    ),
    (
        "POI hors zone",
        """SELECT COUNT(*) FROM dim_poi
           WHERE dist_center_km IS NULL
              OR dist_center_km NOT BETWEEN 0 AND 25"""
    ),
    (
        "Durees transport invalides",
        """SELECT COUNT(*) FROM fact_transit_time
           WHERE minutes IS NULL OR minutes < 0"""
    ),
    (
        "Temperatures incoherentes",
        """SELECT COUNT(*) FROM fact_weather
           WHERE tmin > tmax"""
    ),
    (
        "Probabilites pluie invalides",
        """SELECT COUNT(*) FROM fact_weather
           WHERE rain_prob NOT BETWEEN 0 AND 100"""
    ),
    (
        "Vols non marques comme simules",
        """SELECT COUNT(*) FROM fact_flight_price
           WHERE is_simulated IS DISTINCT FROM TRUE"""
    ),
    (
        "Hebergements marques comme simules",
        """SELECT COUNT(*) FROM fact_listing_price
           WHERE is_simulated IS DISTINCT FROM FALSE"""
    ),
    (
        "Activites sans URL ou date",
        """SELECT COUNT(*) FROM fact_activity_price
           WHERE url IS NULL
              OR NOT starts_with(url, 'https://')
              OR price_date IS NULL"""
    ),
    (
        "Periodes fiscales invalides",
        """SELECT COUNT(*) FROM fact_tourist_tax
           WHERE valid_from IS NULL
              OR valid_to < valid_from"""
    ),
    (
        "Chevauchements des taxes",
        """SELECT COUNT(*)
           FROM fact_tourist_tax a
           JOIN fact_tourist_tax b
             ON a.city_id = b.city_id
            AND a.rowid < b.rowid
           WHERE a.valid_from <= COALESCE(
                     b.valid_to, DATE '9999-12-31')
             AND b.valid_from <= COALESCE(
                     a.valid_to, DATE '9999-12-31')"""
    ),
    (
        "Quartiers invalides des hebergements",
        """SELECT COUNT(*) FROM fact_listing_price l
           WHERE NOT EXISTS (
               SELECT 1 FROM dim_neighbourhood n
               WHERE n.neighbourhood_id = l.neighbourhood_id
                 AND n.city_id = l.city_id
           )"""
    ),
    (
        "Quartiers invalides des transports",
        """SELECT COUNT(*) FROM fact_transit_time t
           WHERE NOT EXISTS (
               SELECT 1 FROM dim_neighbourhood n
               WHERE n.neighbourhood_id = t.neighbourhood_id
                 AND n.city_id = t.city_id
           )"""
    ),
    (
        "Iterations sans execution parente",
        """SELECT COUNT(*) FROM fact_agent_iteration i
           WHERE NOT EXISTS (
               SELECT 1 FROM fact_agent_run r
               WHERE r.run_id = i.run_id
           )"""
    )
]

con = duckdb.connect(str(DB), read_only=True)

passed = 0
failed = 0

try:
    print("=" * 70)
    print("CONTROLE QUALITE DES DONNEES")
    print("=" * 70)

    for label, query in checks:

        anomalies = con.execute(query).fetchone()[0]

        if anomalies == 0:
            status = "OK"
            passed += 1
        else:
            status = "ECHEC"
            failed += 1

        print(f"[{status}] {label} : {anomalies}")

    print("\n" + "=" * 70)
    print("BILAN FINAL")
    print("=" * 70)

    print("Controles reussis :", passed)
    print("Controles echoues :", failed)
    print("Total controles   :", len(checks))

    if failed == 0:
        print("VALIDATION REUSSIE")
    else:
        print("CORRECTIONS NECESSAIRES")

finally:
    con.close()

raise SystemExit(1 if failed else 0)
