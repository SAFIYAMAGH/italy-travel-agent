"""Entrainement et evaluation M4 sur les echantillons AirROI."""

import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import joblib
import numpy as np
import pandas as pd
import torch

from ml.check_airroi_data import main as check_data

from ml.prepare_airroi_data import sha256_file

from ml.prepare_sequences import CONFIG

from ml.train_pipeline import compare_models

from ml.metrics import evaluate_predictions

from ml.models.baseline_persistence import (
    BaselinePersistence
)


ROOT = Path(__file__).resolve().parent

DATA_DIR = ROOT.parent / "data/processed/airroi"

EPOCHS = 20


def make_predictions(model, name, frame, split):

    predictions = model.predict(frame)

    result = frame[[
        "city",
        "listing_id",
        "target_date",
        "target"
    ]].copy()

    result = result.rename(
        columns={"target": "actual_price"}
    )

    result["predicted_price"] = predictions

    result["absolute_error"] = (
        result["actual_price"]
        - result["predicted_price"]
    ).abs()

    result["percentage_error"] = (
        result["absolute_error"]
        / result["actual_price"]
    ) * 100

    result["model"] = name
    result["split"] = split
    result["data_source"] = "airroi"

    return result


def main():

    check_data()

    torch.set_num_threads(2)

    np.random.seed(CONFIG["random_seed"])
    torch.manual_seed(CONFIG["random_seed"])

    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    artifact_dir = (
        ROOT / "artifacts" / "airroi" / run_id
    )

    result_dir = (
        ROOT / "results" / "airroi" / run_id
    )

    sequence_path = DATA_DIR / "sequences.parquet"

    with duckdb.connect(":memory:") as con:

        sequences = con.execute(
            "SELECT * FROM read_parquet(?)",
            [str(sequence_path)]
        ).df()

    sequences = sequences.sort_values(
        ["target_date", "city", "listing_id"]
    ).reset_index(drop=True)

    train = sequences[
        sequences["split"] == "train"
    ].copy()

    validation = sequences[
        sequences["split"] == "validation"
    ].copy()

    test = sequences[
        sequences["split"] == "test"
    ].copy()

    print("\n" + "=" * 65)
    print("M4 - AIRROI REAL DATA TRAINING")
    print("=" * 65)

    print("Train :", len(train))
    print("Validation :", len(validation))
    print("Test :", len(test))

    models, results = compare_models(
        train,
        validation,
        epochs=EPOCHS
    )

    print("\nEvaluation : baseline_persistence")

    persistence = BaselinePersistence()

    persistence_metrics = evaluate_predictions(
        validation["target"],
        persistence.predict(validation)
    )

    models["baseline_persistence"] = persistence

    results = pd.concat(
        [
            results,
            pd.DataFrame([{
                "model": "baseline_persistence",
                **persistence_metrics
            }])
        ],
        ignore_index=True
    )

    results = results.sort_values(
        ["MAE", "model"]
    ).reset_index(drop=True)

    best_name = str(results.iloc[0]["model"])

    print("\nVALIDATION RESULTS")

    print(
        results.round(4).to_string(index=False)
    )

    print("\nSelected model :", best_name)

    artifact_dir.mkdir(
        parents=True,
        exist_ok=False
    )

    result_dir.mkdir(
        parents=True,
        exist_ok=False
    )

    validation_predictions = []

    for name, model in models.items():

        path = artifact_dir / f"{name}.joblib"

        joblib.dump(model, path)

        restored = joblib.load(path)

        np.testing.assert_allclose(
            model.predict(validation),
            restored.predict(validation),
            rtol=1e-6,
            atol=1e-6
        )

        validation_predictions.append(
            make_predictions(
                model,
                name,
                validation,
                "validation"
            )
        )

        print(f"[OK] Saved and verified: {name}")

    # Le test n'est utilise qu'apres
    # la selection definitive sur validation.

    best_model = models[best_name]

    test_results = make_predictions(
        best_model,
        best_name,
        test,
        "test"
    )

    test_metrics = evaluate_predictions(
        test_results["actual_price"],
        test_results["predicted_price"]
    )

    city_metrics = []

    for city, group in test_results.groupby("city"):

        metrics = evaluate_predictions(
            group["actual_price"],
            group["predicted_price"]
        )

        city_metrics.append({
            "city": city,
            "model": best_name,
            "observations": len(group),
            **metrics
        })

    predictions = pd.concat(
        validation_predictions + [test_results],
        ignore_index=True
    )

    predictions["run_id"] = run_id

    results.to_csv(
        result_dir / "validation_metrics.csv",
        index=False
    )

    pd.DataFrame(city_metrics).to_csv(
        result_dir / "test_metrics_by_city.csv",
        index=False
    )

    # Export local prive : identifiants individuels.
    # Ne jamais publier ce fichier sur GitHub.

    predictions.to_csv(
        result_dir / "predictions.csv",
        index=False
    )

    metadata = {
        "run_id": run_id,
        "data_source": "AirROI public samples",
        "source_url": "https://www.airroi.com/data-portal",
        "usage": "non-commercial academic research",
        "raw_redistribution_allowed": False,
        "is_simulated": False,
        "target": CONFIG["target"],
        "lookback": CONFIG["lookback"],
        "forecast_horizon": CONFIG["forecast_horizon"],
        "selection_metric": "MAE",
        "tie_breaker": "model name",
        "best_model": best_name,
        "epochs": EPOCHS,
        "random_seed": CONFIG["random_seed"],
        "train_size": len(train),
        "validation_size": len(validation),
        "test_size": len(test),
        "sequence_file_sha256": sha256_file(sequence_path),
        "preparation_report_sha256": sha256_file(
            DATA_DIR / "preparation_report.json"
        ),
        "test_metrics": {
            key: float(value)
            for key, value in test_metrics.items()
        },
        "evaluation_protocol": (
            "One-month-ahead forecasting with observed "
            "historical lags; fixed models fitted on train only. "
            "Selection on validation; final test on selected model."
        ),
        "production_ready": False
    }

    (result_dir / "experiment.json").write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8"
    )

    print("\nFINAL TEST RESULTS")

    for name, value in test_metrics.items():

        print(f"{name}: {value:.4f}")

    print("\nTEST RESULTS BY CITY")

    print(
        pd.DataFrame(city_metrics)
        .round(4)
        .to_string(index=False)
    )

    print("\nExported predictions :", len(predictions))

    print("Run ID :", run_id)

    print("Models :", artifact_dir)
    print("Results :", result_dir)

    print("\nAIRROI TRAINING COMPLETED")


if __name__ == "__main__":
    main()
