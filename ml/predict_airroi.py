"""Inference experimentale AirROI sans reentrainement."""

import argparse
import json
import re
from pathlib import Path

import duckdb
import joblib
import numpy as np
import pandas as pd

from ml.prepare_airroi_data import sha256_file


ROOT = Path(__file__).resolve().parent

DATA = ROOT.parent / "data/processed/airroi"

ALLOWED_MODELS = {
    "baseline_mean",
    "baseline_persistence",
    "xgboost",
    "lstm",
    "transformer"
}


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--run-id", required=True)

    args = parser.parse_args()

    run_id = args.run_id

    if not re.fullmatch(
        r"\d{8}_\d{6}_\d{6}", run_id
    ):
        raise ValueError("Run ID invalide")

    results = ROOT / "results/airroi" / run_id

    artifacts = ROOT / "artifacts/airroi" / run_id

    experiment = json.loads(
        (results / "experiment.json")
        .read_text(encoding="utf-8")
    )

    if sha256_file(
        DATA / "sequences.parquet"
    ) != experiment["sequence_file_sha256"]:

        raise ValueError(
            "Dataset incompatible avec experiment"
        )

    model_name = experiment["best_model"]

    if model_name not in ALLOWED_MODELS:
        raise ValueError("Modele inconnu")

    if (
        experiment["lookback"] != 3
        or experiment["forecast_horizon"] != 1
    ):
        raise ValueError(
            "Configuration non prise en charge"
        )

    model = joblib.load(
        artifacts / f"{model_name}.joblib"
    )

    with duckdb.connect(":memory:") as con:

        monthly = con.execute("""
            SELECT
                city,
                listing_id,
                date,
                native_rate_avg
            FROM read_parquet(?)
        """, [
            str(DATA / "monthly_prices.parquet")
        ]).df()

    monthly["date"] = pd.to_datetime(
        monthly["date"]
    )

    last_month = monthly["date"].max()

    target_month = last_month + pd.DateOffset(
        months=1
    )

    required_months = [
        last_month - pd.DateOffset(months=i)
        for i in range(3)
    ]

    recent = monthly[
        monthly["date"].isin(required_months)
    ]

    wide = recent.pivot(
        index=["city", "listing_id"],
        columns="date",
        values="native_rate_avg"
    )

    wide = wide.reindex(
        columns=required_months
    ).dropna()

    wide.columns = [
        "lag_1",
        "lag_2",
        "lag_3"
    ]

    features = wide.reset_index()

    if features.empty:
        raise ValueError(
            "Aucun historique recent complet"
        )

    values = features[[
        "lag_1", "lag_2", "lag_3"
    ]].to_numpy()

    if (
        not np.isfinite(values).all()
        or (values <= 0).any()
    ):
        raise ValueError("Prix historiques invalides")

    predictions = np.asarray(
        model.predict(features)
    )

    if (
        predictions.shape != (len(features),)
        or not np.isfinite(predictions).all()
        or (predictions <= 0).any()
    ):
        raise ValueError("Predictions invalides")

    features["predicted_price"] = predictions

    aggregates = (
        features.groupby("city")
        .agg(
            observations=("predicted_price", "size"),
            predicted_mean=("predicted_price", "mean"),
            predicted_median=("predicted_price", "median")
        )
        .reset_index()
    )

    if aggregates["observations"].min() < 10:
        raise ValueError(
            "Groupe trop petit"
        )

    aggregates["model"] = model_name

    aggregates["source"] = "AirROI"

    aggregates["last_observed_month"] = (
        last_month.date().isoformat()
    )

    aggregates["target_month"] = (
        target_month.date().isoformat()
    )

    aggregates["evaluation_status"] = (
        "unobserved_target_not_evaluated"
    )

    aggregates["production_ready"] = False

    output = results / "experimental_projection.csv"

    aggregates.to_csv(
        output,
        index=False
    )

    print("=" * 65)
    print("AIRROI - EXPERIMENTAL INFERENCE")
    print("=" * 65)

    print("Model :", model_name)

    print("Last observed month :", last_month.date())

    print("Target month :", target_month.date())

    print("Eligible listings :", len(features))

    print("\nAggregated price projections :")

    print(
        aggregates[[
            "city",
            "observations",
            "predicted_mean",
            "predicted_median"
        ]].round(2).to_string(index=False)
    )

    print("\nNo retraining performed.")
    print("Target observations unavailable.")
    print("Experimental projection - not for production.")
    print("Output :", output)


if __name__ == "__main__":
    main()
