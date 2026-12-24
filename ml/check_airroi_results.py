"""Validation des resultats experimentaux AirROI."""

import argparse
import json
import re
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from ml.metrics import evaluate_predictions
from ml.prepare_airroi_data import sha256_file


ROOT = Path(__file__).resolve().parent

DATA_DIR = ROOT.parent / "data/processed/airroi"


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--run-id", required=True)

    args = parser.parse_args()

    if not re.fullmatch(
        r"\d{8}_\d{6}_\d{6}", args.run_id
    ):
        raise ValueError("Run ID invalide")

    folder = ROOT / "results" / "airroi" / args.run_id

    metadata = json.loads(
        (folder / "experiment.json")
        .read_text(encoding="utf-8")
    )

    predictions = pd.read_csv(
        folder / "predictions.csv",
        dtype={"listing_id": "string"},
        parse_dates=["target_date"]
    )

    validation_metrics = pd.read_csv(
        folder / "validation_metrics.csv"
    )

    city_metrics = pd.read_csv(
        folder / "test_metrics_by_city.csv"
    )

    validation = predictions[
        predictions["split"] == "validation"
    ]

    test = predictions[
        predictions["split"] == "test"
    ]

    checks = {}

    checks["Run ID"] = (
        metadata["run_id"] == args.run_id
        and predictions["run_id"].eq(args.run_id).all()
    )

    checks["AirROI provenance"] = (
        predictions["data_source"].eq("airroi").all()
        and metadata["is_simulated"] is False
    )

    checks["Sequence fingerprint"] = (
        sha256_file(DATA_DIR / "sequences.parquet")
        == metadata["sequence_file_sha256"]
    )

    checks["No missing values"] = (
        not predictions.isna().any().any()
    )

    checks["Positive finite prices"] = (
        predictions[[
            "actual_price",
            "predicted_price"
        ]].gt(0).all().all()
        and np.isfinite(
            predictions[[
                "actual_price",
                "predicted_price"
            ]]
        ).all().all()
    )

    checks["Unique predictions"] = (
        not predictions.duplicated([
            "city",
            "listing_id",
            "target_date",
            "model",
            "split"
        ]).any()
    )

    models = {
        "baseline_mean",
        "baseline_persistence",
        "xgboost",
        "lstm",
        "transformer"
    }

    checks["Five validation models"] = (
        set(validation["model"]) == models
        and set(validation_metrics["model"]) == models
    )

    checks["Validation size"] = (
        len(validation)
        == metadata["validation_size"] * len(models)
    )

    checks["Test size"] = (
        len(test) == metadata["test_size"]
    )

    checks["Selected model only on test"] = (
        set(test["model"]) == {
            metadata["best_model"]
        }
    )

    checks["Temporal separation"] = (
        validation["target_date"].max()
        < test["target_date"].min()
    )

    checks["Absolute errors"] = np.allclose(
        predictions["absolute_error"],
        abs(
            predictions["actual_price"]
            - predictions["predicted_price"]
        )
    )

    checks["Percentage errors"] = np.allclose(
        predictions["percentage_error"],
        predictions["absolute_error"]
        / predictions["actual_price"] * 100
    )

    # Verification du prix cible et de l'ensemble
    # temporel par rapport aux sequences sources.

    with duckdb.connect(":memory:") as con:

        source = con.execute(
            "SELECT * FROM read_parquet(?)",
            [str(DATA_DIR / "sequences.parquet")]
        ).df()

    source["listing_id"] = (
        source["listing_id"].astype("string")
    )

    source["target_date"] = pd.to_datetime(
        source["target_date"]
    )

    keys = [
        "city", "listing_id", "target_date", "split"
    ]

    merged = predictions.merge(
        source[keys + ["target"]],
        on=keys,
        how="left",
        validate="many_to_one"
    )

    checks["Targets match source dataset"] = (
        merged["target"].notna().all()
        and np.allclose(
            merged["actual_price"],
            merged["target"]
        )
    )

    expected_validation = set(
        source[source["split"] == "validation"][keys]
        .itertuples(index=False, name=None)
    )

    expected_test = set(
        source[source["split"] == "test"][keys]
        .itertuples(index=False, name=None)
    )

    for name in sorted(models):

        group = validation[
            validation["model"] == name
        ]

        checks[f"Validation coverage - {name}"] = (
            set(group[keys].itertuples(
                index=False, name=None
            ))
            == expected_validation
        )

        reference = validation_metrics[
            validation_metrics["model"] == name
        ].iloc[0]

        calculated = evaluate_predictions(
            group["actual_price"],
            group["predicted_price"]
        )

        checks[f"Metrics consistency - {name}"] = all(
            np.isclose(
                calculated[key],
                reference[key],
                rtol=1e-6
            )
            for key in calculated
        )

    checks["Complete test coverage"] = (
        set(test[keys].itertuples(
            index=False, name=None
        )) == expected_test
    )

    ranked = validation_metrics.sort_values(
        ["MAE", "model"]
    )

    checks["Best model selection"] = (
        ranked.iloc[0]["model"]
        == metadata["best_model"]
    )

    calculated_test = evaluate_predictions(
        test["actual_price"],
        test["predicted_price"]
    )

    checks["Global test metrics"] = all(
        np.isclose(
            calculated_test[key],
            metadata["test_metrics"][key],
            rtol=1e-6
        )
        for key in calculated_test
    )

    for _, row in city_metrics.iterrows():

        city = row["city"]

        group = test[test["city"] == city]

        calculated = evaluate_predictions(
            group["actual_price"],
            group["predicted_price"]
        )

        checks[f"Test metrics - {city}"] = (
            len(group) == row["observations"]
            and all(
                np.isclose(
                    calculated[key],
                    row[key],
                    rtol=1e-6
                )
                for key in calculated
            )
        )

    print("=" * 65)
    print("AIRROI - EXPERIMENT QUALITY CHECK")
    print("=" * 65)

    for name, passed in checks.items():

        print(
            f"[{'PASS' if passed else 'FAIL'}] {name}"
        )

    total_passed = sum(
        bool(value)
        for value in checks.values()
    )

    quality = {
        "run_id": args.run_id,
        "passed": total_passed,
        "total": len(checks),
        "checks": {
            name: bool(value)
            for name, value in checks.items()
        }
    }

    (folder / "quality_report.json").write_text(
        json.dumps(quality, indent=2),
        encoding="utf-8"
    )

    print(
        "\nQuality checks :",
        total_passed,
        "/",
        len(checks)
    )

    if not all(checks.values()):
        raise SystemExit(1)

    print("EXPERIMENT VALIDATION SUCCESSFUL")


if __name__ == "__main__":
    main()
