"""Preparation du dataset historique AirROI pour M4."""

import hashlib
import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from ml.prepare_sequences import (
    CONFIG,
    build_sequences,
    split_sequences
)


ROOT = Path(__file__).resolve().parent.parent

RAW = ROOT / "data/raw/airroi"
OUTPUT = ROOT / "data/processed/airroi"

TARGET = CONFIG["target"]
CITIES = CONFIG["cities"]

REQUIRED_COLUMNS = [
    "listing_id",
    "date",
    TARGET
]


def sha256_file(path):

    with path.open("rb") as f:
        return hashlib.file_digest(
            f, "sha256"
        ).hexdigest()


def load_city(city):

    files = sorted(
        (RAW / city).glob("*.csv")
    )

    if len(files) != 1:
        raise ValueError(
            f"{city}: un fichier CSV attendu, "
            f"{len(files)} trouve(s)"
        )

    path = files[0]

    data = pd.read_csv(
        path,
        dtype="string",
        encoding="utf-8-sig",
        low_memory=False
    )

    data.columns = data.columns.str.strip()

    missing = set(REQUIRED_COLUMNS) - set(data.columns)

    if missing:
        raise ValueError(
            f"{city}: colonnes absentes {missing}"
        )

    if data.empty:
        raise ValueError(f"{city}: fichier vide")

    data = data[REQUIRED_COLUMNS].copy()

    data["listing_id"] = (
        data["listing_id"].str.strip()
    )

    if (
        data["listing_id"].isna().any()
        or data["listing_id"].eq("").any()
    ):
        raise ValueError(
            f"{city}: identifiants invalides"
        )

    data["date"] = pd.to_datetime(
        data["date"],
        errors="coerce"
    )

    if data["date"].isna().any():
        raise ValueError(f"{city}: dates invalides")

    if not data["date"].dt.day.eq(1).all():
        raise ValueError(
            f"{city}: dates non mensuelles"
        )

    if not data["date"].between(
        pd.Timestamp(CONFIG["data_start"]),
        pd.Timestamp(CONFIG["data_end"])
    ).all():
        raise ValueError(
            f"{city}: dates hors periode configuree"
        )

    data[TARGET] = pd.to_numeric(
        data[TARGET],
        errors="coerce"
    ).astype(float)

    prices = data[TARGET].to_numpy()

    if not np.isfinite(prices).all():
        raise ValueError(
            f"{city}: prix non finis"
        )

    if (prices <= 0).any():
        raise ValueError(
            f"{city}: prix non positifs"
        )

    if data.duplicated(
        ["listing_id", "date"]
    ).any():
        raise ValueError(
            f"{city}: doublons temporels"
        )

    data["city"] = city
    data["source_id"] = "airroi"
    data["is_simulated"] = False

    metadata = {
        "city": city,
        "file": path.relative_to(ROOT).as_posix(),
        "sha256": sha256_file(path),
        "size_bytes": path.stat().st_size,
        "observations": len(data),
        "listings": int(
            data["listing_id"].nunique()
        ),
        "date_min": str(
            data["date"].min().date()
        ),
        "date_max": str(
            data["date"].max().date()
        )
    }

    return data, metadata


def export_parquet(frame, path):

    temporary = path.with_suffix(".tmp.parquet")

    with duckdb.connect(":memory:") as con:

        con.register("export_data", frame)

        destination = str(temporary).replace(
            "'", "''"
        )

        con.execute(
            "COPY export_data "
            f"TO '{destination}' "
            "(FORMAT PARQUET, COMPRESSION ZSTD)"
        )

    temporary.replace(path)


def summarize_split(frame):

    return {
        "sequences": len(frame),
        "date_min": str(
            frame["target_date"].min().date()
        ),
        "date_max": str(
            frame["target_date"].max().date()
        ),
        "by_city": {
            str(city): int(count)
            for city, count in
            frame["city"].value_counts().items()
        }
    }


def main():

    frames = []
    sources = []

    for city in CITIES:

        data, metadata = load_city(city)

        frames.append(data)
        sources.append(metadata)

        print(
            f"[OK] {city}: "
            f"{len(data)} observations, "
            f"{metadata['listings']} hebergements"
        )

    monthly = pd.concat(
        frames, ignore_index=True
    )

    monthly = monthly.sort_values(
        ["city", "listing_id", "date"]
    ).reset_index(drop=True)

    sequences = build_sequences(monthly)

    train, validation, test = split_sequences(
        sequences
    )

    splits = {
        "train": train,
        "validation": validation,
        "test": test
    }

    for name, frame in splits.items():

        if frame.empty:
            raise ValueError(
                f"Ensemble vide : {name}"
            )

        if set(frame["city"]) != set(CITIES):
            raise ValueError(
                f"Villes manquantes : {name}"
            )

    if (
        train["target_date"].max()
        >= validation["target_date"].min()
    ):
        raise ValueError(
            "Chevauchement train-validation"
        )

    if (
        validation["target_date"].max()
        >= test["target_date"].min()
    ):
        raise ValueError(
            "Chevauchement validation-test"
        )

    combined = pd.concat(
        [
            frame.assign(split=name)
            for name, frame in splits.items()
        ],
        ignore_index=True
    )

    if len(combined) != len(sequences):
        raise ValueError(
            "Sequences perdues pendant le decoupage"
        )

    if combined.duplicated(
        ["city", "listing_id", "target_date"]
    ).any():
        raise ValueError(
            "Sequences dupliquees"
        )

    possible_windows = int(
        (
            monthly.groupby(
                ["city", "listing_id"]
            ).size() - CONFIG["lookback"]
        ).clip(lower=0).sum()
    )

    report = {
        "data_source": "AirROI public samples",
        "is_simulated": False,
        "source_url": "https://www.airroi.com/data-portal",
        "usage": "non-commercial academic research",
        "raw_redistribution_allowed": False,
        "target": TARGET,
        "lookback": CONFIG["lookback"],
        "forecast_horizon": CONFIG["forecast_horizon"],
        "observations": len(monthly),
        "listings": int(
            monthly[
                ["city", "listing_id"]
            ].drop_duplicates().shape[0]
        ),
        "sequences": len(sequences),
        "excluded_non_consecutive_windows": (
            possible_windows - len(sequences)
        ),
        "sources": sources,
        "splits": {
            name: summarize_split(frame)
            for name, frame in splits.items()
        }
    }

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    export_parquet(
        monthly,
        OUTPUT / "monthly_prices.parquet"
    )

    export_parquet(
        combined,
        OUTPUT / "sequences.parquet"
    )

    (OUTPUT / "preparation_report.json").write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("M4 - PREPARATION AIRROI")
    print("=" * 60)

    print("Observations :", len(monthly))
    print("Sequences :", len(sequences))

    print(
        "Fenetres non consecutives exclues :",
        report["excluded_non_consecutive_windows"]
    )

    print("\nREPARTITION TEMPORELLE")

    for name, frame in splits.items():

        print(
            f"{name}: {len(frame)} sequences | "
            f"{frame['target_date'].min().date()} -> "
            f"{frame['target_date'].max().date()}"
        )

    print("\nREPARTITION PAR VILLE")

    print(
        combined.groupby(
            ["city", "split"]
        ).size().unstack().to_string()
    )

    print("\nFichiers :", OUTPUT)
    print("PREPARATION AIRROI REUSSIE")


if __name__ == "__main__":
    main()
