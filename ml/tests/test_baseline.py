import numpy as np
import pandas as pd
import pytest

from ml.models.baseline import BaselineMean
from ml.metrics import evaluate_predictions


def test_mean_prediction():
    data = pd.DataFrame({
        "lag_1": [140],
        "lag_2": [120],
        "lag_3": [100]
    })

    predictions = BaselineMean().predict(data)

    assert predictions[0] == pytest.approx(120)


def test_multiple_predictions():
    data = pd.DataFrame({
        "lag_1": [140, 230],
        "lag_2": [120, 220],
        "lag_3": [100, 210]
    })

    predictions = BaselineMean().predict(data)

    np.testing.assert_allclose(
        predictions, [120, 220]
    )


def test_constant_prices():
    data = pd.DataFrame({
        "lag_1": [150],
        "lag_2": [150],
        "lag_3": [150]
    })

    assert BaselineMean().predict(data)[0] == 150


def test_empty_dataset():
    data = pd.DataFrame(
        columns=["lag_1", "lag_2", "lag_3"]
    )

    with pytest.raises(ValueError):
        BaselineMean().predict(data)


def test_negative_price():
    data = pd.DataFrame({
        "lag_1": [-100],
        "lag_2": [120],
        "lag_3": [130]
    })

    with pytest.raises(ValueError):
        BaselineMean().predict(data)


def test_missing_price():
    data = pd.DataFrame({
        "lag_1": [np.nan],
        "lag_2": [120],
        "lag_3": [130]
    })

    with pytest.raises(ValueError):
        BaselineMean().predict(data)


def test_baseline_evaluation():
    data = pd.DataFrame({
        "lag_1": [140],
        "lag_2": [120],
        "lag_3": [100],
        "target": [150]
    })

    predictions = BaselineMean().predict(data)

    metrics = evaluate_predictions(
        data["target"], predictions
    )

    assert metrics["MAE"] == pytest.approx(30)
    assert metrics["RMSE"] == pytest.approx(30)
    assert metrics["MAPE"] == pytest.approx(20)


def test_no_target_leakage():
    data = pd.DataFrame({
        "lag_1": [140],
        "lag_2": [120],
        "lag_3": [100],
        "target": [150]
    })

    first = BaselineMean().predict(data)

    data["target"] = 9999

    second = BaselineMean().predict(data)

    np.testing.assert_allclose(first, second)
