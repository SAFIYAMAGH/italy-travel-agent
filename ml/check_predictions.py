import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from ml.metrics import evaluate_predictions


ROOT = Path(__file__).resolve().parent



def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()

    run_id = args.run_id

    folder = ROOT / "results" / "synthetic" / run_id

    data = pd.read_csv(folder / "predictions.csv")
    validation_metrics = pd.read_csv(
        folder / "validation_metrics.csv"
    )

    with open(
        folder / "experiment.json",
        encoding="utf-8"
    ) as f:
        metadata = json.load(f)

    checks = {}

    checks["Total predictions"] = len(data) == 300

    checks["Missing values"] = not data.isna().any().any()

    checks["Unique predictions"] = not data.duplicated([
        "run_id", "city", "listing_id",
        "target_date", "model", "split"
    ]).any()

    checks["Positive prices"] = (
        data[["actual_price", "predicted_price"]] > 0
    ).all().all()

    checks["Finite prices"] = np.isfinite(
        data[["actual_price", "predicted_price"]]
    ).all().all()

    checks["Three cities"] = set(data["city"]) == {
        "rome", "florence", "milan"
    }

    checks["Four models"] = set(data["model"]) == {
        "baseline_mean", "xgboost", "lstm", "transformer"
    }

    checks["Synthetic source"] = (
        data["data_source"] == "synthetic"
    ).all()

    checks["Run identifier"] = (
        data["run_id"] == run_id
    ).all()

    checks["Absolute errors"] = np.allclose(
        data["absolute_error"],
        abs(data["actual_price"] - data["predicted_price"])
    )

    checks["Percentage errors"] = np.allclose(
        data["percentage_error"],
        data["absolute_error"] / data["actual_price"] * 100
    )

    validation = data[data["split"] == "validation"]
    test = data[data["split"] == "test"]

    checks["Validation size"] = len(validation) == 240
    checks["Test size"] = len(test) == 60

    checks["Temporal separation"] = (
        validation["target_date"].max()
        < test["target_date"].min()
    )

    checks["Selected test model"] = set(test["model"]) == {
        metadata["best_model"]
    }

    for _, row in validation_metrics.iterrows():

        name = row["model"]

        subset = validation[validation["model"] == name]

        metrics = evaluate_predictions(
            subset["actual_price"],
            subset["predicted_price"]
        )

        checks[f"Metrics consistency - {name}"] = (
            np.allclose(
                [metrics["MAE"], metrics["RMSE"], metrics["MAPE"]],
                [row["MAE"], row["RMSE"], row["MAPE"]],
                rtol=1e-6
            )
        )

    test_metrics = evaluate_predictions(
        test["actual_price"],
        test["predicted_price"]
    )

    checks["Test metrics consistency"] = all(
        np.isclose(
            test_metrics[key],
            metadata["test_metrics"][key]
        )
        for key in test_metrics
    )

    print("=" * 60)
    print("M4 - PREDICTIONS QUALITY CHECK")
    print("=" * 60)

    for name, passed in checks.items():

        status = "PASS" if passed else "FAIL"

        print(f"[{status}] {name}")

    passed_count = sum(bool(v) for v in checks.values())

    print(f"\nQuality checks: {passed_count}/{len(checks)}")

    if not all(checks.values()):
        raise SystemExit(1)

    print("All quality checks passed.")
    print("Synthetic results ready for BI demonstration.")


if __name__ == "__main__":
    main()
