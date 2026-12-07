import numpy as np
import pytest
import torch

from ml.train_pipeline import (
    make_synthetic_data,
    compare_models
)

from ml.prepare_sequences import (
    build_sequences,
    split_sequences
)


def test_synthetic_dataset():

    data = make_synthetic_data()

    assert len(data) == 360
    assert data["city"].nunique() == 3
    assert data["listing_id"].nunique() == 30

    assert not data.duplicated(
        ["city", "listing_id", "date"]
    ).any()


def test_pipeline_temporal_split():

    data = make_synthetic_data()
    sequences = build_sequences(data)

    train, validation, test = split_sequences(sequences)

    assert len(sequences) == 270
    assert len(train) == 150
    assert len(validation) == 60
    assert len(test) == 60

    assert train["target_date"].max() < validation["target_date"].min()
    assert validation["target_date"].max() < test["target_date"].min()


def test_compare_all_models():

    torch.set_num_threads(2)

    sequences = build_sequences(make_synthetic_data())

    train, validation, test = split_sequences(sequences)

    models, results = compare_models(
        train,
        validation,
        epochs=2
    )

    expected = {
        "baseline_mean",
        "xgboost",
        "lstm",
        "transformer"
    }

    assert set(models.keys()) == expected
    assert set(results["model"]) == expected
    assert len(results) == 4

    assert np.isfinite(
        results[["MAE", "RMSE", "MAPE"]].to_numpy()
    ).all()

    assert results["MAE"].is_monotonic_increasing

    best_model = models[results.iloc[0]["model"]]

    predictions = best_model.predict(test)

    assert len(predictions) == len(test)
    assert np.isfinite(predictions).all()
    assert (predictions > 0).all()


def test_reject_temporal_overlap():

    sequences = build_sequences(make_synthetic_data())

    train, validation, test = split_sequences(sequences)

    with pytest.raises(ValueError):
        compare_models(train, train)


def test_reject_empty_dataset():

    sequences = build_sequences(make_synthetic_data())

    train, validation, test = split_sequences(sequences)

    with pytest.raises(ValueError):
        compare_models(train.iloc[:0], validation)
