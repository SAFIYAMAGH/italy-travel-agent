import numpy as np
import pytest

from ml.metrics import evaluate_predictions


def test_perfect_prediction():
    result = evaluate_predictions(
        [100, 200, 300],
        [100, 200, 300]
    )

    assert result["MAE"] == 0
    assert result["RMSE"] == 0
    assert result["MAPE"] == 0


def test_known_errors():
    result = evaluate_predictions(
        [100, 200],
        [110, 180]
    )

    assert result["MAE"] == pytest.approx(15)
    assert result["RMSE"] == pytest.approx(np.sqrt(250))
    assert result["MAPE"] == pytest.approx(10)


def test_incompatible_dimensions():
    with pytest.raises(ValueError):
        evaluate_predictions([100, 200], [100])


def test_empty_vectors():
    with pytest.raises(ValueError):
        evaluate_predictions([], [])


def test_zero_price():
    with pytest.raises(ValueError):
        evaluate_predictions([0, 100], [10, 110])


def test_negative_actual_price():
    with pytest.raises(ValueError):
        evaluate_predictions([-100], [110])


def test_missing_value():
    with pytest.raises(ValueError):
        evaluate_predictions([np.nan], [110])


def test_invalid_prediction():
    with pytest.raises(ValueError):
        evaluate_predictions([100], [np.inf])
