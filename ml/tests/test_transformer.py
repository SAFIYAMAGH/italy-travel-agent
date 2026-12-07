import numpy as np
import pandas as pd
import pytest
import torch

from ml.models.transformer_model import (
    TransformerModel,
    TransformerNetwork
)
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


@pytest.fixture(scope="module")
def trained_model():
    torch.set_num_threads(2)

    data = make_data()

    model = TransformerModel(epochs=20)

    return model.fit(data.iloc[:160])


def test_network_dimensions():
    network = TransformerNetwork()

    X = torch.rand(10, 3, 1)

    output = network(X)

    assert output.shape == (10,)


def test_position_encoding():
    network = TransformerNetwork()

    assert network.position_encoding.shape == (1, 3, 16)
    assert network.position_encoding.requires_grad


def test_attention_heads():
    network = TransformerNetwork()

    assert network.encoder.layers[0].self_attn.num_heads == 2


def test_transformer_architecture(trained_model):
    assert isinstance(
        trained_model.model,
        TransformerNetwork
    )

    assert not any(
        isinstance(layer, torch.nn.LSTM)
        for layer in trained_model.model.modules()
    )


def test_training(trained_model):
    assert trained_model.is_fitted
    assert len(trained_model.loss_history) == 20
    assert np.isfinite(trained_model.loss_history).all()


def test_learning_progress(trained_model):
    history = trained_model.loss_history

    assert history[-1] < history[0]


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
        TransformerModel().predict(make_data())


def test_invalid_features():
    data = make_data()
    data.loc[0, "lag_1"] = np.nan

    with pytest.raises(ValueError):
        TransformerModel().fit(data)


def test_invalid_target():
    data = make_data()
    data.loc[0, "target"] = -100

    with pytest.raises(ValueError):
        TransformerModel().fit(data)


def test_chronological_order():
    data = pd.DataFrame({
        "lag_1": [140],
        "lag_2": [120],
        "lag_3": [100]
    })

    features = TransformerModel()._prepare_features(data)

    np.testing.assert_allclose(
        features, [[100, 120, 140]]
    )


def test_train_only_normalization(trained_model):
    train = make_data().iloc[:160]

    X = train[
        ["lag_3", "lag_2", "lag_1"]
    ].to_numpy(dtype=np.float32)

    y = train["target"].to_numpy(dtype=np.float32)

    assert trained_model.x_mean == pytest.approx(X.mean())
    assert trained_model.x_std == pytest.approx(X.std())
    assert trained_model.y_mean == pytest.approx(y.mean())
    assert trained_model.y_std == pytest.approx(y.std())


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
