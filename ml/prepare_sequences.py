import json
from pathlib import Path

import pandas as pd
import numpy as np


ROOT = Path(__file__).resolve().parent

with open(ROOT / "config/forecast_config.json",
          encoding="utf-8-sig") as f:
    CONFIG = json.load(f)


def build_sequences(data):
    lookback = CONFIG["lookback"]
    target = CONFIG["target"]
    rows = []

    if CONFIG["forecast_horizon"] != 1:
        raise ValueError("Horizon non pris en charge")

    data = data.copy()
    data["date"] = pd.to_datetime(data["date"])
    data["month"] = data["date"].dt.to_period("M")

    if data.duplicated(["city", "listing_id", "month"]).any():
        raise ValueError("Doublons detectes")

    for (city, listing_id), group in data.groupby(
        ["city", "listing_id"]
    ):
        group = group.sort_values("month")

        prices = group[target].to_numpy(dtype=float)
        months = group["month"].tolist()

        for i in range(lookback, len(group)):
            window = prices[i-lookback:i+1]
            dates = months[i-lookback:i+1]

            expected = list(pd.period_range(
                end=months[i],
                periods=lookback+1,
                freq="M"
            ))

            if dates != expected:
                continue

            if not np.isfinite(window).all():
                continue

            if (window <= 0).any():
                continue

            row = {
                "city": city,
                "listing_id": listing_id,
                "target_date": months[i].to_timestamp(),
                "target": prices[i]
            }

            for lag in range(1, lookback+1):
                row[f"lag_{lag}"] = prices[i-lag]

            rows.append(row)

    columns = [
        "city", "listing_id", "target_date", "target"
    ] + [f"lag_{lag}" for lag in range(1, lookback+1)]

    return pd.DataFrame(rows, columns=columns)


def split_sequences(data):
    dates = data["target_date"]

    train_end = pd.Timestamp(CONFIG["train_end"])
    val_end = pd.Timestamp(CONFIG["validation_end"])
    test_end = pd.Timestamp(CONFIG["test_end"])

    train = data[dates <= train_end].copy()

    validation = data[
        (dates > train_end) & (dates <= val_end)
    ].copy()

    test = data[
        (dates > val_end) & (dates <= test_end)
    ].copy()

    return train, validation, test
