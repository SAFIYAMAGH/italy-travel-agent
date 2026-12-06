"""Planification automatique du pipeline ETL."""

import sys
from pathlib import Path

from prefect.schedules import Cron
from prefect_etl import etl_pipeline

if __name__ == "__main__":

    if len(sys.argv) != 2:
        raise SystemExit("Usage: python scripts/serve_etl.py WORKSPACE")

    workspace = Path(sys.argv[1]).resolve()
    project = Path(__file__).resolve().parent.parent

    if workspace == project:
        raise RuntimeError("Execution sur la base originale interdite")

    if not (workspace / "data/warehouse.duckdb").is_file():
        raise FileNotFoundError("Warehouse de test absent")

    etl_pipeline.serve(
        name="italy-etl-daily-test",
        schedules=[
            Cron("0 8 * * *", timezone="Africa/Tunis")
        ],
        parameters={
            "workspace": str(workspace)
        },
        limit=1,
        pause_on_shutdown=True,
        tags=["ETL", "DuckDB", "Italy", "Test"]
    )
