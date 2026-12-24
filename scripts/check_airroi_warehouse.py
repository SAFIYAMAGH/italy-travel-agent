"""Controle qualite du schema analytique AirROI."""

import argparse
import hashlib
import json
from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parent.parent

DB = ROOT / "data/warehouse.duckdb"

DATA = ROOT / "data/processed/airroi"

TABLES = [
    "model_run",
    "city_month_history",
    "validation_metrics",
    "test_city_metrics",
    "city_month_evaluation"
]


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--run-id", required=True)

    args = parser.parse_args()

    run_id = args.run_id

    preparation = json.loads(
        (DATA / "preparation_report.json")
        .read_text(encoding="utf-8")
    )

    metadata = json.loads(
        (
            ROOT / "ml/results/airroi"
            / run_id / "experiment.json"
        ).read_text(encoding="utf-8")
    )

    checks = {}

    snapshot = {}

    with duckdb.connect(
        str(DB),
        read_only=True
    ) as con:

        def scalar(sql, parameters=None):

            return con.execute(
                sql,
                parameters or []
            ).fetchall()[0][0]

        checks["Original schema has 13 tables"] = (
            scalar("""
                SELECT COUNT(*)
                FROM information_schema.tables
                WHERE table_schema = 'main'
                  AND table_type = 'BASE TABLE'
            """) == 13
        )

        checks["Forecast schema has 5 tables"] = (
            scalar("""
                SELECT COUNT(*)
                FROM information_schema.tables
                WHERE table_schema = 'forecast'
                  AND table_type = 'BASE TABLE'
            """) == 5
        )

        expected_counts = {
            "model_run": 1,
            "city_month_history": 36,
            "validation_metrics": 5,
            "test_city_metrics": 3,
            "city_month_evaluation": 6
        }

        for table, expected in expected_counts.items():

            rows = con.execute(
                f"SELECT * FROM forecast.{table} "
                "WHERE run_id = ? "
                "ORDER BY ALL",
                [run_id]
            ).fetchall()

            checks[f"Row count - {table}"] = (
                len(rows) == expected
            )

            snapshot[table] = rows

        checks["No individual listing identifiers"] = (
            scalar("""
                SELECT COUNT(*)
                FROM information_schema.columns
                WHERE table_schema = 'forecast'
                  AND column_name = 'listing_id'
            """) == 0
        )

        for table in [
            "city_month_history",
            "test_city_metrics",
            "city_month_evaluation"
        ]:

            checks[f"City relationships - {table}"] = (
                scalar(f"""
                    SELECT COUNT(*)
                    FROM forecast.{table} f
                    LEFT JOIN main.dim_city c
                        ON f.city_id = c.city_id
                    WHERE f.run_id = ?
                      AND c.city_id IS NULL
                """, [run_id]) == 0
            )

        checks["Historical observation coverage"] = (
            scalar("""
                SELECT SUM(observations)
                FROM forecast.city_month_history
                WHERE run_id = ?
            """, [run_id]) == preparation["observations"]
        )

        checks["Test observation coverage"] = (
            scalar("""
                SELECT SUM(observations)
                FROM forecast.test_city_metrics
                WHERE run_id = ?
            """, [run_id]) == metadata["test_size"]
        )

        checks["Monthly test coverage"] = (
            scalar("""
                SELECT SUM(observations)
                FROM forecast.city_month_evaluation
                WHERE run_id = ?
            """, [run_id]) == metadata["test_size"]
        )

        checks["Validation observation coverage"] = (
            scalar("""
                SELECT SUM(observations)
                FROM forecast.validation_metrics
                WHERE run_id = ?
            """, [run_id])
            == metadata["validation_size"] * 5
        )

        checks["Best model consistency"] = (
            scalar("""
                SELECT best_model
                FROM forecast.model_run
                WHERE run_id = ?
            """, [run_id]) == metadata["best_model"]
        )

        checks["Model not marked production ready"] = (
            scalar("""
                SELECT production_ready
                FROM forecast.model_run
                WHERE run_id = ?
            """, [run_id]) is False
        )

        checks["Historical price validity"] = (
            scalar("""
                SELECT COUNT(*)
                FROM forecast.city_month_history
                WHERE run_id = ?
                  AND (
                      mean_price <= 0
                      OR median_price <= 0
                      OR NOT isfinite(mean_price)
                      OR NOT isfinite(median_price)
                  )
            """, [run_id]) == 0
        )

        checks["Evaluation price validity"] = (
            scalar("""
                SELECT COUNT(*)
                FROM forecast.city_month_evaluation
                WHERE run_id = ?
                  AND (
                      observed_mean <= 0
                      OR predicted_mean <= 0
                      OR NOT isfinite(observed_mean)
                      OR NOT isfinite(predicted_mean)
                  )
            """, [run_id]) == 0
        )

        print("=" * 65)
        print("AIRROI WAREHOUSE QUALITY CHECK")
        print("=" * 65)

        for name, passed in checks.items():

            print(
                f"[{'PASS' if passed else 'FAIL'}] {name}"
            )

        print("\n=== HISTORICAL COVERAGE ===")

        print(con.execute("""
            SELECT
                c.city_name,
                COUNT(*) AS months,
                SUM(h.observations) AS observations,
                MIN(h.month) AS first_month,
                MAX(h.month) AS last_month
            FROM forecast.city_month_history h
            JOIN main.dim_city c USING(city_id)
            WHERE h.run_id = ?
            GROUP BY c.city_name
            ORDER BY c.city_name
        """, [run_id]).df().to_string(index=False))

    fingerprint = hashlib.sha256(
        json.dumps(
            snapshot,
            default=str,
            sort_keys=True
        ).encode("utf-8")
    ).hexdigest()

    passed = sum(
        bool(value)
        for value in checks.values()
    )

    report = {
        "run_id": run_id,
        "passed": passed,
        "total": len(checks),
        "fingerprint": fingerprint,
        "checks": checks
    }

    (
        DATA / f"warehouse_quality_{run_id}.json"
    ).write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("\nFingerprint :", fingerprint)

    print(
        "Quality checks :",
        passed, "/", len(checks)
    )

    if not all(checks.values()):
        raise SystemExit(1)

    print("AIRROI WAREHOUSE VALIDATION SUCCESSFUL")


if __name__ == "__main__":
    main()
