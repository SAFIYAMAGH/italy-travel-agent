"""Controle qualite des sequences historiques AirROI."""

import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from ml.prepare_sequences import CONFIG
from ml.prepare_airroi_data import sha256_file


ROOT = Path(__file__).resolve().parent.parent

FOLDER = ROOT / "data/processed/airroi"

TARGET = CONFIG["target"]


def main():

    report = json.loads(
        (FOLDER / "preparation_report.json")
        .read_text(encoding="utf-8")
    )

    with duckdb.connect(":memory:") as con:

        monthly = con.execute(
            "SELECT * FROM read_parquet(?)",
            [str(FOLDER / "monthly_prices.parquet")]
        ).df()

        sequences = con.execute(
            "SELECT * FROM read_parquet(?)",
            [str(FOLDER / "sequences.parquet")]
        ).df()

    monthly["date"] = pd.to_datetime(
        monthly["date"]
    )

    sequences["target_date"] = pd.to_datetime(
        sequences["target_date"]
    )

    checks = {}

    checks["Observation count"] = (
        len(monthly) == report["observations"]
    )

    checks["Sequence count"] = (
        len(sequences) == report["sequences"]
    )

    checks["Listing count"] = (
        monthly[
            ["city", "listing_id"]
        ].drop_duplicates().shape[0]
        == report["listings"]
    )

    checks["No missing monthly values"] = (
        not monthly.isna().any().any()
    )

    checks["No missing sequence values"] = (
        not sequences.isna().any().any()
    )

    checks["Unique monthly observations"] = (
        not monthly.duplicated([
            "city", "listing_id", "date"
        ]).any()
    )

    checks["Unique sequences"] = (
        not sequences.duplicated([
            "city", "listing_id", "target_date"
        ]).any()
    )

    checks["Three cities"] = (
        set(monthly["city"])
        == set(sequences["city"])
        == set(CONFIG["cities"])
    )

    columns = [
        "target",
        "lag_1",
        "lag_2",
        "lag_3"
    ]

    checks["Finite sequence prices"] = (
        np.isfinite(sequences[columns]).all().all()
    )

    checks["Positive sequence prices"] = (
        sequences[columns].gt(0).all().all()
    )

    checks["Positive finite monthly prices"] = (
        np.isfinite(monthly[TARGET]).all()
        and monthly[TARGET].gt(0).all()
    )

    checks["AirROI source"] = (
        monthly["source_id"].eq("airroi").all()
    )

    checks["Non-synthetic data"] = (
        monthly["is_simulated"].eq(False).all()
    )

    checks["Source fingerprints"] = all(
        sha256_file(ROOT / source["file"])
        == source["sha256"]
        for source in report["sources"]
    )

    train = sequences[
        sequences["split"] == "train"
    ]

    validation = sequences[
        sequences["split"] == "validation"
    ]

    test = sequences[
        sequences["split"] == "test"
    ]

    checks["Valid split labels"] = (
        set(sequences["split"])
        == {"train", "validation", "test"}
    )

    checks["Temporal train-validation separation"] = (
        train["target_date"].max()
        < validation["target_date"].min()
    )

    checks["Temporal validation-test separation"] = (
        validation["target_date"].max()
        < test["target_date"].min()
    )

    checks["Configured temporal boundaries"] = (
        train["target_date"].le(
            pd.Timestamp(CONFIG["train_end"])
        ).all()
        and validation["target_date"].gt(
            pd.Timestamp(CONFIG["train_end"])
        ).all()
        and validation["target_date"].le(
            pd.Timestamp(CONFIG["validation_end"])
        ).all()
        and test["target_date"].gt(
            pd.Timestamp(CONFIG["validation_end"])
        ).all()
        and test["target_date"].le(
            pd.Timestamp(CONFIG["test_end"])
        ).all()
    )

    for name, frame in [
        ("train", train),
        ("validation", validation),
        ("test", test)
    ]:

        checks[f"{name} size consistency"] = (
            len(frame)
            == report["splits"][name]["sequences"]
        )

        checks[f"{name} city coverage"] = (
            set(frame["city"])
            == set(CONFIG["cities"])
        )

    # Verification independante de chaque prix
    # par rapport aux observations mensuelles.

    for lag in range(4):

        column = "target" if lag == 0 else f"lag_{lag}"

        reference = monthly[
            ["city", "listing_id", "date", TARGET]
        ].copy()

        reference["target_date"] = (
            reference["date"]
            + pd.DateOffset(months=lag)
        )

        reference = reference.rename(
            columns={TARGET: "reference_price"}
        )

        merged = sequences.merge(
            reference[[
                "city",
                "listing_id",
                "target_date",
                "reference_price"
            ]],
            on=[
                "city",
                "listing_id",
                "target_date"
            ],
            how="left",
            validate="one_to_one"
        )

        checks[f"{column} matches historical source"] = (
            merged["reference_price"].notna().all()
            and np.allclose(
                merged[column],
                merged["reference_price"],
                rtol=0,
                atol=1e-9
            )
        )

    # Verification que toutes les sequences
    # consecutives eligibles ont ete conservees.

    keys = ["city", "listing_id", "target_date"]

    expected = monthly[
        ["city", "listing_id", "date"]
    ].rename(
        columns={"date": "target_date"}
    )

    for lag in range(1, CONFIG["lookback"] + 1):

        previous = expected.iloc[:0].copy()

        previous = monthly[
            ["city", "listing_id", "date"]
        ].copy()

        previous["target_date"] = (
            previous["date"]
            + pd.DateOffset(months=lag)
        )

        expected = expected.merge(
            previous[keys],
            on=keys,
            how="inner"
        )

    checks["All eligible sequences retained"] = (
        set(expected[keys].itertuples(
            index=False, name=None
        ))
        == set(sequences[keys].itertuples(
            index=False, name=None
        ))
    )

    print("=" * 65)
    print("M4 - AIRROI DATA QUALITY")
    print("=" * 65)

    for name, result in checks.items():

        status = "PASS" if result else "FAIL"

        print(f"[{status}] {name}")

    passed = sum(bool(v) for v in checks.values())

    quality = {
        "data_source": "AirROI public samples",
        "passed": passed,
        "total": len(checks),
        "checks": {
            name: bool(result)
            for name, result in checks.items()
        }
    }

    (FOLDER / "quality_report.json").write_text(
        json.dumps(quality, indent=2),
        encoding="utf-8"
    )

    print("\nQuality checks :", passed, "/", len(checks))

    if not all(checks.values()):
        raise SystemExit(1)

    print("AIRROI DATA VALIDATION SUCCESSFUL")


if __name__ == "__main__":
    main()
