import numpy as np
import pandas as pd
import pytest

from ml.models.xgboost_model import XGBoostModel
from ml.metrics import evaluate_predictions


def make_data():
    rng = np.random.default_rng(42)

    data = pd.DataFrame({
        "lag_1": rng.uniform(50, 300, 200),
        "lag_2": rng.uniform(50, 300, 200),
        "lag_3": rng.uniform(50, 300, 200)
    })

    data["target"] = (
        0.6 * data["lag_1"]
        + 0.3 * data["lag_2"]
        + 0.1 * data["lag_3"]
    )

    return data


@pytest.fixture
def trained_model():
    data = make_data()
    return XGBoostModel().fit(data.iloc[:160])


def test_training():
    model = XGBoostModel()
    model.fit(make_data())

    assert model.is_fitted


def test_prediction_shape(trained_model):
    predictions = trained_model.predict(
        make_data().iloc[160:]
    )

    assert predictions.shape == (40,)


def test_positive_predictions(trained_model):
    predictions = trained_model.predict(make_data())

    assert np.isfinite(predictions).all()
    assert (predictions > 0).all()


def test_predict_before_training():
    with pytest.raises(RuntimeError):
        XGBoostModel().predict(make_data())


def test_invalid_features():
    data = make_data()
    data.loc[0, "lag_1"] = np.nan

    with pytest.raises(ValueError):
        XGBoostModel().fit(data)


def test_invalid_target():
    data = make_data()
    data.loc[0, "target"] = -100

    with pytest.raises(ValueError):
        XGBoostModel().fit(data)


def test_no_target_leakage(trained_model):
    data = make_data().iloc[160:].copy()

    first = trained_model.predict(data)

    data["target"] = 99999

    second = trained_model.predict(data)

    np.testing.assert_allclose(first, second)


def test_evaluation(trained_model):
    test = make_data().iloc[160:]

    predictions = trained_model.predict(test)

    metrics = evaluate_predictions(
        test["target"], predictions
    )

    assert np.isfinite(list(metrics.values())).all()

    assert metrics["MAE"] >= 0
    assert metrics["RMSE"] >= metrics["MAE"] - 1e-9
    assert metrics["MAPE"] >= 0


def test_reproducibility():
    data = make_data()

    first = XGBoostModel().fit(data.iloc[:160])
    second = XGBoostModel().fit(data.iloc[:160])

    np.testing.assert_allclose(
        first.predict(data.iloc[160:]),
        second.predict(data.iloc[160:])
    )
