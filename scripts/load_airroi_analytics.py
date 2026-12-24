"""Integration des resultats agreges AirROI dans DuckDB."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import duckdb
import pandas as pd

from ml.prepare_airroi_data import sha256_file


ROOT = Path(__file__).resolve().parent.parent

DB = ROOT / "data/warehouse.duckdb"

DATA = ROOT / "data/processed/airroi"

SCHEMA = ROOT / "scripts/sql/forecast_schema.sql"


def quoted(name):

    return '"' + name.replace('"', '""') + '"'


def main_tables(con):

    tables = con.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_catalog = current_database()
          AND table_schema = 'main'
          AND table_type = 'BASE TABLE'
        ORDER BY table_name
    """).fetchall()

    return [row[0] for row in tables]


def check_original_tables(con, expected):

    tables = main_tables(con)

    if set(tables) != set(expected):
        raise ValueError(
            "Liste des tables originales modifiee"
        )

    for table in tables:

        name = quoted(table)

        count = con.execute(
            f"SELECT COUNT(*) FROM main.{name}"
        ).fetchall()[0][0]

        if count != expected[table]:
            raise ValueError(
                f"Volume original modifie : {table}"
            )

        for first, second in [
            (f"main.{name}", f"before_airroi.main.{name}"),
            (f"before_airroi.main.{name}", f"main.{name}")
        ]:

            differences = con.execute(f"""
                SELECT COUNT(*)
                FROM (
                    SELECT * FROM {first}
                    EXCEPT ALL
                    SELECT * FROM {second}
                ) AS delta
            """).fetchall()[0][0]

            if differences:
                raise ValueError(
                    f"Contenu original modifie : {table}"
                )

    print(
        f"[OK] {len(tables)} tables originales intactes"
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--run-id", required=True)

    parser.add_argument(
        "--backup",
        required=True,
        type=Path
    )

    args = parser.parse_args()

    run_id = args.run_id

    if not re.fullmatch(
        r"\d{8}_\d{6}_\d{6}", run_id
    ):
        raise ValueError("Run ID invalide")

    backup = args.backup.resolve()

    if not DB.is_file():
        raise FileNotFoundError(DB)

    if not backup.is_file() or backup == DB.resolve():
        raise ValueError("Sauvegarde invalide")

    backup_manifest = json.loads(
        (
            backup.parent / "backup_manifest.json"
        ).read_text(encoding="utf-8")
    )

    if sha256_file(backup) != backup_manifest["sha256"]:
        raise ValueError(
            "Empreinte de sauvegarde invalide"
        )

    print("[OK] Sauvegarde verifiee")

    # Revalidation des donnees et resultats prives.

    subprocess.run(
        [sys.executable, "-m", "ml.check_airroi_data"],
        cwd=ROOT,
        check=True
    )

    subprocess.run(
        [
            sys.executable,
            "-m",
            "ml.check_airroi_results",
            "--run-id",
            run_id
        ],
        cwd=ROOT,
        check=True
    )

    folder = ROOT / "ml/results/airroi" / run_id

    experiment_path = folder / "experiment.json"

    metadata = json.loads(
        experiment_path.read_text(encoding="utf-8")
    )

    validation = pd.read_csv(
        folder / "validation_metrics.csv"
    )

    cities = pd.read_csv(
        folder / "test_metrics_by_city.csv"
    )

    detail = pd.read_csv(
        folder / "predictions.csv",
        usecols=[
            "city",
            "target_date",
            "model",
            "split",
            "actual_price",
            "predicted_price"
        ],
        parse_dates=["target_date"]
    )

    test = detail[
        detail["split"] == "test"
    ].copy()

    target = metadata["target"]

    with duckdb.connect(":memory:") as reader:

        monthly = reader.execute(
            "SELECT * FROM read_parquet(?)",
            [str(DATA / "monthly_prices.parquet")]
        ).df()

    monthly["date"] = pd.to_datetime(
        monthly["date"]
    )

    history = (
        monthly.groupby(["city", "date"])
        .agg(
            observations=(target, "size"),
            mean_price=(target, "mean"),
            median_price=(target, "median")
        )
        .reset_index()
        .rename(columns={"date": "month"})
    )

    evaluation = (
        test.groupby([
            "city", "target_date", "model"
        ])
        .agg(
            observations=("actual_price", "size"),
            observed_mean=("actual_price", "mean"),
            predicted_mean=("predicted_price", "mean")
        )
        .reset_index()
        .rename(
            columns={"target_date": "target_month"}
        )
    )

    for frame in [history, evaluation]:

        if frame["observations"].min() < 10:
            raise ValueError(
                "Agregat avec trop peu d'observations"
            )

    metrics = metadata["test_metrics"]

    sequence_hash = sha256_file(
        DATA / "sequences.parquet"
    )

    experiment_hash = sha256_file(
        experiment_path
    )

    run = pd.DataFrame([{
        "run_id": run_id,
        "data_source": "AirROI public samples",
        "source_url": metadata["source_url"],
        "target_name": target,
        "best_model": metadata["best_model"],
        "selection_metric": metadata["selection_metric"],
        "lookback": metadata["lookback"],
        "forecast_horizon": metadata["forecast_horizon"],
        "train_size": metadata["train_size"],
        "validation_size": metadata["validation_size"],
        "test_size": metadata["test_size"],
        "history_start": monthly["date"].min().date(),
        "history_end": monthly["date"].max().date(),
        "test_mae": metrics["MAE"],
        "test_rmse": metrics["RMSE"],
        "test_mape": metrics["MAPE"],
        "sequence_sha256": sequence_hash,
        "experiment_sha256": experiment_hash,
        "production_ready": False
    }])

    if sequence_hash != metadata["sequence_file_sha256"]:
        raise ValueError(
            "Sequences differentes de l'experiment"
        )

    validation = validation.rename(
        columns={
            "MAE": "mae",
            "RMSE": "rmse",
            "MAPE": "mape"
        }
    )

    validation["observations"] = metadata[
        "validation_size"
    ]

    cities = cities.rename(
        columns={
            "MAE": "mae",
            "RMSE": "rmse",
            "MAPE": "mape"
        }
    )

    with duckdb.connect(str(DB)) as con:

        backup_sql = backup.as_posix().replace(
            "'", "''"
        )

        con.execute(
            f"ATTACH '{backup_sql}' "
            "AS before_airroi (READ_ONLY)"
        )

        expected = backup_manifest["table_counts"]

        check_original_tables(con, expected)

        mapping = dict(
            con.execute("""
                SELECT lower(city_name), city_id
                FROM main.dim_city
            """).fetchall()
        )

        for frame in [
            history, cities, evaluation
        ]:

            frame["city_id"] = frame["city"].map(
                mapping
            )

            if frame["city_id"].isna().any():
                raise ValueError("Ville inconnue")

            frame["city_id"] = (
                frame["city_id"].astype(int)
            )

        for frame in [
            history, validation, cities, evaluation
        ]:

            frame["run_id"] = run_id

        imports = {
            "model_run": run,
            "city_month_history": history[[
                "run_id",
                "city_id",
                "month",
                "observations",
                "mean_price",
                "median_price"
            ]],
            "validation_metrics": validation[[
                "run_id",
                "model",
                "observations",
                "mae",
                "rmse",
                "mape"
            ]],
            "test_city_metrics": cities[[
                "run_id",
                "city_id",
                "model",
                "observations",
                "mae",
                "rmse",
                "mape"
            ]],
            "city_month_evaluation": evaluation[[
                "run_id",
                "city_id",
                "target_month",
                "model",
                "observations",
                "observed_mean",
                "predicted_mean"
            ]]
        }

        con.execute("BEGIN TRANSACTION")

        try:

            con.execute(
                SCHEMA.read_text(
                    encoding="utf-8-sig"
                )
            )

            existing = con.execute("""
                SELECT experiment_sha256, sequence_sha256
                FROM forecast.model_run
                WHERE run_id = ?
            """, [run_id]).fetchone()

            if existing and existing != (
                experiment_hash, sequence_hash
            ):
                raise ValueError(
                    "Run ID existant avec contenu different"
                )

            # Remplacement du meme run uniquement.
            # Permet de relancer sans doublons.

            for table in reversed(list(imports)):

                con.execute(
                    f"DELETE FROM forecast.{table} "
                    "WHERE run_id = ?",
                    [run_id]
                )

            loaded = {}

            for table, frame in imports.items():

                if frame.isna().any().any():
                    raise ValueError(
                        f"Valeur manquante : {table}"
                    )

                con.register(
                    "incoming_data", frame
                )

                columns = ", ".join(
                    quoted(c) for c in frame.columns
                )

                con.execute(f"""
                    INSERT INTO forecast.{table}
                    ({columns})
                    SELECT {columns}
                    FROM incoming_data
                """)

                count = con.execute(
                    f"SELECT COUNT(*) "
                    f"FROM forecast.{table} "
                    "WHERE run_id = ?",
                    [run_id]
                ).fetchall()[0][0]

                if count != len(frame):
                    raise ValueError(
                        f"Chargement incomplet : {table}"
                    )

                con.unregister("incoming_data")

                loaded[table] = count

                print(
                    f"[OK] forecast.{table}: {count}"
                )

            check_original_tables(con, expected)

            con.execute("COMMIT")

        except Exception:

            con.execute("ROLLBACK")

            print("[ROLLBACK] Integration annulee")

            raise

    report = {
        "run_id": run_id,
        "original_tables_preserved": len(expected),
        "forecast_tables_loaded": loaded,
        "data_source": "AirROI public samples",
        "individual_listing_data_loaded": False
    }

    (
        DATA / f"warehouse_integration_{run_id}.json"
    ).write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("AIRROI WAREHOUSE INTEGRATION SUCCESSFUL")
    print("=" * 60)


if __name__ == "__main__":
    main()
