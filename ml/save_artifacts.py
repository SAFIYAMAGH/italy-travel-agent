import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import torch

from ml.train_pipeline import (
    make_synthetic_data,
    compare_models
)

from ml.prepare_sequences import (
    build_sequences,
    split_sequences
)

from ml.metrics import evaluate_predictions


ROOT = Path(__file__).resolve().parent


def main():

    torch.set_num_threads(2)

    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    artifact_dir = ROOT / "artifacts" / "synthetic" / run_id
    result_dir = ROOT / "results" / "synthetic" / run_id

    artifact_dir.mkdir(parents=True, exist_ok=True)
    result_dir.mkdir(parents=True, exist_ok=True)

    data = make_synthetic_data()
    sequences = build_sequences(data)

    train, validation, test = split_sequences(sequences)

    models, results = compare_models(
        train,
        validation,
        epochs=20
    )

    for name, model in models.items():

        path = artifact_dir / f"{name}.joblib"

        joblib.dump(model, path)

        restored_model = joblib.load(path)

        np.testing.assert_allclose(
            model.predict(validation),
            restored_model.predict(validation),
            rtol=1e-6,
            atol=1e-6
        )

        print(f"[OK] Saved and verified: {name}")

    results.to_csv(
        result_dir / "validation_metrics.csv",
        index=False
    )

    best_name = results.iloc[0]["model"]

    predictions = models[best_name].predict(test)

    test_metrics = evaluate_predictions(
        test["target"],
        predictions
    )

    metadata = {
        "run_id": run_id,
        "data_source": "synthetic",
        "selection_metric": "MAE",
        "best_model": best_name,
        "epochs": 20,
        "train_size": len(train),
        "validation_size": len(validation),
        "test_size": len(test),
        "test_metrics": test_metrics,
        "production_ready": False
    }

    with open(
        result_dir / "experiment.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(metadata, f, indent=4)

    print("\nBest model:", best_name)
    print("Models:", artifact_dir)
    print("Results:", result_dir)
    print("\nAll models saved and verified.")
    print("No AirROI data used.")


if __name__ == "__main__":
    main()
