import pandas as pd
import pytest

from ml.prepare_sequences import build_sequences, split_sequences


def make_data():
    return pd.DataFrame({
        "city": ["rome"] * 12,
        "listing_id": ["1001"] * 12,
        "date": pd.date_range(
            "2025-11-01", periods=12, freq="MS"
        ),
        "native_rate_avg": [
            100, 110, 120, 130, 140, 150,
            160, 170, 180, 190, 200, 210
        ]
    })


def test_number_of_sequences():
    sequences = build_sequences(make_data())
    assert len(sequences) == 9


def test_first_sequence():
    sequences = build_sequences(make_data())
    first = sequences.iloc[0]

    assert first["lag_3"] == 100
    assert first["lag_2"] == 110
    assert first["lag_1"] == 120
    assert first["target"] == 130


def test_target_date():
    sequences = build_sequences(make_data())
    assert sequences.iloc[0]["target_date"] == pd.Timestamp(
        "2026-02-01"
    )


def test_temporal_split():
    sequences = build_sequences(make_data())
    train, validation, test = split_sequences(sequences)

    assert len(train) == 5
    assert len(validation) == 2
    assert len(test) == 2

    assert train["target_date"].max() < validation["target_date"].min()
    assert validation["target_date"].max() < test["target_date"].min()


def test_duplicate_detection():
    data = make_data()
    data = pd.concat([data, data.iloc[[0]]])

    with pytest.raises(ValueError):
        build_sequences(data)


def test_missing_month():
    data = make_data().drop(index=1)
    sequences = build_sequences(data)

    assert len(sequences) == 7


def test_invalid_price():
    data = make_data()
    data.loc[0, "native_rate_avg"] = -100

    sequences = build_sequences(data)
    assert len(sequences) == 8


def test_multiple_listings():
    first = make_data()
    second = make_data()
    second["listing_id"] = "1002"

    data = pd.concat([first, second], ignore_index=True)
    sequences = build_sequences(data)

    assert len(sequences) == 18
    assert sequences["listing_id"].nunique() == 2
