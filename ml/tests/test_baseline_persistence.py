import numpy as np
import pandas as pd
import pytest

from ml.models.baseline_persistence import (
    BaselinePersistence
)


def test_prediction():

    data = pd.DataFrame({
        "lag_1": [100, 150, 200]
    })

    predictions = BaselinePersistence().predict(data)

    np.testing.assert_allclose(
        predictions,
        [100, 150, 200]
    )


def test_prediction_shape():

    data = pd.DataFrame({
        "lag_1": [100, 200]
    })

    result = BaselinePersistence().predict(data)

    assert result.shape == (2,)


@pytest.mark.parametrize(
    "value",
    [0, -100, np.nan, np.inf]
)
def test_invalid_price(value):

    data = pd.DataFrame({
        "lag_1": [value]
    })

    with pytest.raises(ValueError):
        BaselinePersistence().predict(data)


def test_empty_dataset():

    data = pd.DataFrame({
        "lag_1": []
    })

    with pytest.raises(ValueError):
        BaselinePersistence().predict(data)


def test_missing_feature():

    data = pd.DataFrame({
        "lag_2": [100]
    })

    with pytest.raises(ValueError):
        BaselinePersistence().predict(data)


def test_no_target_leakage():

    data = pd.DataFrame({
        "lag_1": [100, 150],
        "target": [120, 160]
    })

    model = BaselinePersistence()

    first = model.predict(data)

    data["target"] = 99999

    second = model.predict(data)

    np.testing.assert_allclose(first, second)
