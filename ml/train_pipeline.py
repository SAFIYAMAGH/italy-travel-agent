import numpy as np
import pandas as pd
import torch

from ml.prepare_sequences import (
    CONFIG,
    build_sequences,
    split_sequences
)

from ml.metrics import evaluate_predictions
from ml.models.baseline import BaselineMean
from ml.models.xgboost_model import XGBoostModel
from ml.models.lstm_model import LSTMModel
from ml.models.transformer_model import TransformerModel


def make_synthetic_data():

    rng = np.random.default_rng(CONFIG["random_seed"])

    dates = pd.date_range(
        CONFIG["data_start"],
        CONFIG["data_end"],
        freq="MS"
    )

    rows = []

    for city in CONFIG["cities"]:

        for listing_id in range(10):

            base = rng.uniform(80, 250)
            trend = rng.uniform(-2, 4)

            for i, date in enumerate(dates):

                season = 20 * np.sin(2 * np.pi * i / 12)
                noise = rng.normal(0, 5)

                price = max(
                    20,
                    base + trend * i + season + noise
                )

                rows.append({
                    "city": city,
                    "listing_id": f"synthetic_{city}_{listing_id}",
                    "date": date,
                    CONFIG["target"]: price
                })

    return pd.DataFrame(rows)


def compare_models(train, validation, epochs=20):

    if train.empty or validation.empty:
        raise ValueError("Dataset vide")

    if train["target_date"].max() >= validation["target_date"].min():
        raise ValueError("Decoupage temporel invalide")

    factories = {
        "baseline_mean": lambda: BaselineMean(),
        "xgboost": lambda: XGBoostModel(),
        "lstm": lambda: LSTMModel(epochs=epochs),
        "transformer": lambda: TransformerModel(epochs=epochs)
    }

    trained_models = {}
    results = []

    for name, factory in factories.items():

        print(f"\nEvaluation : {name}")

        model = factory()

        if name != "baseline_mean":
            model.fit(train)

        predictions = model.predict(validation)

        metrics = evaluate_predictions(
            validation["target"],
            predictions
        )

        results.append({
            "model": name,
            **metrics
        })

        trained_models[name] = model

    results = pd.DataFrame(results)

    results = results.sort_values(
        "MAE"
    ).reset_index(drop=True)

    return trained_models, results


def main():

    torch.set_num_threads(2)

    print("=" * 60)
    print("M4 - TEST DU PIPELINE SUR DONNEES SYNTHETIQUES")
    print("=" * 60)

    data = make_synthetic_data()

    sequences = build_sequences(data)

    train, validation, test = split_sequences(sequences)

    print(f"Observations : {len(data)}")
    print(f"Sequences : {len(sequences)}")
    print(f"Train : {len(train)}")
    print(f"Validation : {len(validation)}")
    print(f"Test : {len(test)}")

    if test.empty:
        raise ValueError("Dataset de test vide")

    if validation["target_date"].max() >= test["target_date"].min():
        raise ValueError("Decoupage de test invalide")

    models, results = compare_models(
        train,
        validation,
        epochs=20
    )

    print("\nRESULTATS DE VALIDATION SYNTHETIQUE")

    print(results.round(4).to_string(index=False))

    best_name = results.iloc[0]["model"]
    best_model = models[best_name]

    print(f"\nMeilleur modele sur validation : {best_name}")

    predictions = best_model.predict(test)

    test_metrics = evaluate_predictions(
        test["target"],
        predictions
    )

    print("\nEVALUATION FINALE SUR TEST SYNTHETIQUE")

    for metric, value in test_metrics.items():
        print(f"{metric} : {value:.4f}")

    print("\nPipeline termine avec succes.")
    print("Aucune donnee AirROI utilisee.")


if __name__ == "__main__":
    main()
