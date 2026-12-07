import argparse
import json
from pathlib import Path

import joblib
import pandas as pd

from ml.train_pipeline import make_synthetic_data

from ml.prepare_sequences import (
    build_sequences,
    split_sequences
)


ROOT = Path(__file__).resolve().parent



def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()

    run_id = args.run_id

    result_dir = ROOT / "results" / "synthetic" / run_id
    artifact_dir = ROOT / "artifacts" / "synthetic" / run_id

    with open(
        result_dir / "experiment.json",
        encoding="utf-8"
    ) as f:
        metadata = json.load(f)

    if metadata["data_source"] != "synthetic":
        raise ValueError("Only synthetic data allowed")

    data = make_synthetic_data()

    sequences = build_sequences(data)

    train, validation, test = split_sequences(sequences)

    frames = []

    for name in [
        "baseline_mean",
        "xgboost",
        "lstm",
        "transformer"
    ]:

        model = joblib.load(
            artifact_dir / f"{name}.joblib"
        )

        splits = [("validation", validation)]

        if name == metadata["best_model"]:
            splits.append(("test", test))

        for split_name, dataset in splits:

            result = dataset[
                ["city", "listing_id", "target_date", "target"]
            ].copy()

            result = result.rename(
                columns={"target": "actual_price"}
            )

            result["predicted_price"] = model.predict(dataset)

            result["absolute_error"] = (
                result["actual_price"]
                - result["predicted_price"]
            ).abs()

            result["percentage_error"] = (
                result["absolute_error"]
                / result["actual_price"]
            ) * 100

            result["model"] = name
            result["split"] = split_name
            result["data_source"] = "synthetic"
            result["run_id"] = run_id

            frames.append(result)

    predictions = pd.concat(
        frames,
        ignore_index=True
    )

    output = result_dir / "predictions.csv"

    predictions.to_csv(output, index=False)

    print("Predictions exported:", len(predictions))

    print(
        predictions.groupby(
            ["split", "model"]
        ).size()
    )

    print("\nCSV:", output)
    print("No retraining performed.")
    print("No AirROI data used.")


if __name__ == "__main__":
    main()
