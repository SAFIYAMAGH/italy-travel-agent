import argparse
import json
from pathlib import Path

import joblib
import pandas as pd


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

    best_name = metadata["best_model"]

    model = joblib.load(
        artifact_dir / f"{best_name}.joblib"
    )

    data = pd.DataFrame({
        "lag_3": [100.0],
        "lag_2": [120.0],
        "lag_1": [140.0]
    })

    prediction = model.predict(data)[0]

    print("=" * 50)
    print("M4 - SYNTHETIC PREDICTION")
    print("=" * 50)

    print(f"Model: {best_name}")
    print("Month M-3: 100 EUR")
    print("Month M-2: 120 EUR")
    print("Month M-1: 140 EUR")
    print(f"Predicted price: {prediction:.2f} EUR")

    print("\nNo retraining performed.")
    print("Synthetic model - not for production.")


if __name__ == "__main__":
    main()
