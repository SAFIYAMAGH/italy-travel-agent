"""Orchestration ETL avec Prefect."""

import os
import re
import sys
import subprocess
from pathlib import Path

from prefect import flow, task
from prefect.cache_policies import NO_CACHE

PROJECT = Path(__file__).resolve().parent.parent


@task(
    task_run_name="{script}",
    log_prints=True,
    cache_policy=NO_CACHE,
    retries=0
)
def run_script(script: str, workspace: str):

    root = Path(workspace).resolve()
    script_path = root / "scripts" / script

    if not script_path.is_file():
        raise FileNotFoundError(script_path)

    print(f"Execution : {script}")

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env
    )

    print(result.stdout)

    if result.stderr:
        print(result.stderr)

    if result.returncode != 0:
        raise RuntimeError(f"Echec du script : {script}")

    if script == "check_dictionary.py":
        if not re.search(r"\b0\s+écart", result.stdout):
            raise RuntimeError("Dictionnaire non conforme")

    if script == "check_warehouse.py":
        if re.search(
            r"(anomalies|villes invalides|sources invalides)"
            r"\s*=\s*[1-9]\d*",
            result.stdout
        ):
            raise RuntimeError("Anomalies dans le warehouse")

    print(f"Script termine : {script}")


@flow(name="Italy-Travel-ETL", log_prints=True)
def etl_pipeline(workspace: str):

    root = Path(workspace).resolve()

    if root == PROJECT:
        raise RuntimeError(
            "Execution sur la base originale interdite pendant les tests"
        )

    if not (root / "data/warehouse.duckdb").is_file():
        raise FileNotFoundError("Warehouse de test absent")

    print(f"Environnement ETL : {root}")

    
    
    
   
    use_pbf = (root / "data/raw/osm_pbf").is_dir()

    print("Mode POI :", "PBF local" if use_pbf else "Overpass")

    scripts = [
        "download_airbnb.py",
        "download_gtfs.py",
        "check_raw_files.py",
        *(["check_pbf_files.py"] if use_pbf else []),
        "load_airbnb.py",
        "load_date.py",
        "load_poi_pbf.py" if use_pbf else "load_poi.py",
        "load_transit.py",
        "load_flights.py",
        "load_activity_prices.py",
        "load_weather.py",
        "check_dictionary.py",
        "check_warehouse.py",
        "check_data_quality.py"
    ]



    for script in scripts:
        run_script(script, str(root))

    print("PIPELINE ETL VALIDE")


if __name__ == "__main__":

    if len(sys.argv) != 2:
        raise SystemExit("Usage: python scripts/prefect_etl.py WORKSPACE")

    etl_pipeline(sys.argv[1])
