"""Visualisations scientifiques agregees AirROI."""

import argparse
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent

GREEN = "#246B59"
GOLD = "#D5A23C"
BLUE = "#527C9B"
GRAY = "#91A4AD"

CITY_NAMES = {
    "rome": "Rome",
    "florence": "Florence",
    "milan": "Milan"
}

MODEL_NAMES = {
    "baseline_mean": "Baseline Mean",
    "baseline_persistence": "Persistence",
    "xgboost": "XGBoost",
    "lstm": "LSTM",
    "transformer": "Transformer"
}


def save_figure(fig, path):

    fig.text(
        0.5, 0.015,
        "Source : AirROI (airroi.com) | "
        "Echantillons historiques - usage academique",
        ha="center",
        fontsize=9,
        color="#666666"
    )

    fig.tight_layout(
        rect=[0, 0.04, 1, 0.95]
    )

    fig.savefig(
        path,
        dpi=220,
        bbox_inches="tight",
        facecolor="white"
    )

    plt.close(fig)

    print("[OK]", path.name)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--run-id", required=True)

    args = parser.parse_args()

    if not re.fullmatch(
        r"\d{8}_\d{6}_\d{6}", args.run_id
    ):
        raise ValueError("Run ID invalide")

    results = (
        ROOT / "ml/results/airroi" / args.run_id
    )

    figures = (
        ROOT / "docs/figures/airroi" / args.run_id
    )

    public_results = (
        ROOT / "docs/results/airroi" / args.run_id
    )

    metadata = json.loads(
        (results / "experiment.json")
        .read_text(encoding="utf-8")
    )

    quality = json.loads(
        (results / "quality_report.json")
        .read_text(encoding="utf-8")
    )

    preparation = json.loads(
        (
            ROOT / "data/processed/airroi/"
            "preparation_report.json"
        ).read_text(encoding="utf-8")
    )

    if (
        quality["run_id"] != args.run_id
        or quality["passed"] != quality["total"]
    ):
        raise ValueError(
            "Experiment non valide"
        )

    validation = pd.read_csv(
        results / "validation_metrics.csv"
    ).sort_values("MAE")

    cities = pd.read_csv(
        results / "test_metrics_by_city.csv"
    ).sort_values("city")

    predictions = pd.read_csv(
        results / "predictions.csv",
        usecols=[
            "city",
            "target_date",
            "actual_price",
            "predicted_price",
            "split",
            "model"
        ],
        parse_dates=["target_date"]
    )

    test = predictions[
        predictions["split"] == "test"
    ].copy()

    best_model = metadata["best_model"]

    if set(test["model"]) != {best_model}:
        raise ValueError(
            "Modele de test incorrect"
        )

    figures.mkdir(
        parents=True,
        exist_ok=True
    )

    public_results.mkdir(
        parents=True,
        exist_ok=True
    )

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titleweight": "bold",
        "axes.grid": True,
        "grid.alpha": 0.18
    })

    # FIGURE 1 : repartition du dataset.

    city_order = ["florence", "milan", "rome"]

    labels = [
        CITY_NAMES[city]
        for city in city_order
    ]

    fig, ax = plt.subplots(figsize=(9, 5))

    bottom = np.zeros(len(city_order))

    for split, color in [
        ("train", GREEN),
        ("validation", GOLD),
        ("test", BLUE)
    ]:

        counts = np.array([
            preparation["splits"][split]["by_city"][city]
            for city in city_order
        ])

        bars = ax.bar(
            labels,
            counts,
            bottom=bottom,
            label=split.capitalize(),
            color=color,
            width=0.55
        )

        ax.bar_label(
            bars,
            label_type="center",
            color="white",
            fontweight="bold"
        )

        bottom += counts

    ax.set_ylabel("Nombre de sequences")

    ax.set_title(
        "Repartition des sequences par ville et ensemble"
    )

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.10),
        ncol=3,
        frameon=False
    )

    save_figure(
        fig,
        figures / "01_dataset_distribution.png"
    )

    # FIGURE 2 : comparaison sur validation.

    names = validation["model"].map(MODEL_NAMES)

    colors = [
        GREEN if name == best_model else GRAY
        for name in validation["model"]
    ]

    fig, axes = plt.subplots(
        1, 3,
        figsize=(14, 5),
        sharey=True
    )

    for ax, metric, unit in zip(
        axes,
        ["MAE", "RMSE", "MAPE"],
        ["EUR", "EUR", "%"]
    ):

        bars = ax.barh(
            names,
            validation[metric],
            color=colors
        )

        ax.bar_label(
            bars,
            fmt="%.2f",
            padding=4
        )

        ax.set_xlim(
            0,
            validation[metric].max() * 1.25
        )

        ax.set_xlabel(unit)

        ax.set_title(metric)

    axes[0].invert_yaxis()

    fig.suptitle(
        "Comparaison des cinq modeles sur la validation",
        fontsize=15,
        fontweight="bold"
    )

    save_figure(
        fig,
        figures / "02_model_comparison.png"
    )

    # FIGURE 3 : evaluation finale par ville.

    fig, axes = plt.subplots(
        1, 3,
        figsize=(14, 5)
    )

    city_labels = cities["city"].map(CITY_NAMES)

    for ax, metric, unit in zip(
        axes,
        ["MAE", "RMSE", "MAPE"],
        ["EUR", "EUR", "%"]
    ):

        bars = ax.bar(
            city_labels,
            cities[metric],
            color=[GREEN, GOLD, BLUE],
            width=0.6
        )

        ax.bar_label(
            bars,
            fmt="%.2f",
            padding=4
        )

        ax.set_ylim(
            0,
            cities[metric].max() * 1.25
        )

        ax.set_ylabel(unit)

        ax.set_title(metric)

    fig.suptitle(
        f"Evaluation finale par ville - "
        f"{MODEL_NAMES[best_model]}",
        fontsize=15,
        fontweight="bold"
    )

    save_figure(
        fig,
        figures / "03_test_performance_by_city.png"
    )

    # FIGURE 4 : prix observes et predits
    # uniquement sous forme agregee.

    monthly = (
        test.groupby(
            ["city", "target_date"]
        )
        .agg(
            observations=("actual_price", "size"),
            observed_mean=("actual_price", "mean"),
            predicted_mean=("predicted_price", "mean")
        )
        .reset_index()
    )

    if monthly["observations"].min() < 10:
        raise ValueError(
            "Groupe trop petit pour une publication agregee"
        )

    fig, axes = plt.subplots(
        1, 3,
        figsize=(14, 5),
        sharey=True
    )

    for ax, city in zip(axes, city_order):

        group = monthly[
            monthly["city"] == city
        ].sort_values("target_date")

        x = np.arange(len(group))

        width = 0.35

        first = ax.bar(
            x - width / 2,
            group["observed_mean"],
            width=width,
            label="Observe",
            color=GREEN
        )

        second = ax.bar(
            x + width / 2,
            group["predicted_mean"],
            width=width,
            label="Predit",
            color=GOLD
        )

        ax.bar_label(
            first,
            fmt="%.1f",
            fontsize=9,
            padding=3
        )

        ax.bar_label(
            second,
            fmt="%.1f",
            fontsize=9,
            padding=3
        )

        ax.set_xticks(
            x,
            group["target_date"].dt.strftime("%m/%Y")
        )

        ax.set_title(CITY_NAMES[city])

    axes[0].set_ylabel("Prix moyen journalier (EUR)")

    maximum = monthly[
        ["observed_mean", "predicted_mean"]
    ].max().max()

    axes[0].set_ylim(0, maximum * 1.2)

    axes[0].legend(frameon=False)

    fig.suptitle(
        "Prix moyens observes et predits sur le test",
        fontsize=15,
        fontweight="bold"
    )

    save_figure(
        fig,
        figures / "04_observed_vs_predicted.png"
    )

    # Resultats publiables : aucune ligne
    # individuelle, aucun identifiant de listing.

    validation.to_csv(
        public_results / "validation_metrics.csv",
        index=False
    )

    cities.to_csv(
        public_results / "test_metrics_by_city.csv",
        index=False
    )

    monthly.to_csv(
        public_results / "test_monthly_aggregates.csv",
        index=False
    )

    summary = {
        "run_id": args.run_id,
        "source": "AirROI",
        "source_url": "https://www.airroi.com/data-portal",
        "usage": "non-commercial academic research",
        "observations": preparation["observations"],
        "listings": preparation["listings"],
        "sequences": preparation["sequences"],
        "splits": preparation["splits"],
        "best_model": best_model,
        "selection_metric": metadata["selection_metric"],
        "test_metrics": metadata["test_metrics"],
        "quality_checks": quality["passed"],
        "quality_total": quality["total"],
        "production_ready": False
    }

    (public_results / "experiment_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8"
    )

    print("\nFigures :", figures)
    print("Public aggregates :", public_results)
    print("No individual listing data exported.")
    print("SCIENTIFIC VISUALIZATIONS COMPLETED")


if __name__ == "__main__":
    main()
