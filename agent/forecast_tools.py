"""Consultation des statistiques historiques AirROI.

Service en lecture seule, sans modification du budget.
"""

from datetime import date
from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parent.parent

DB = ROOT / "data/warehouse.duckdb"

CITY_ALIASES = {
    "rome": "Rome",
    "roma": "Rome",
    "florence": "Florence",
    "firenze": "Florence",
    "milan": "Milan",
    "milano": "Milan"
}


def normalize_city(city):

    if not isinstance(city, str):
        raise ValueError("Ville invalide")

    normalized = CITY_ALIASES.get(
        city.strip().casefold()
    )

    if normalized is None:
        raise ValueError("Ville non prise en charge")

    return normalized


def get_price_context(
    city,
    travel_date=None,
    run_id=None,
    db=DB
):

    city = normalize_city(city)

    requested_month = None

    if travel_date is not None:

        if not isinstance(travel_date, str):
            raise ValueError(
                "Date attendue au format YYYY-MM-DD"
            )

        try:

            parsed = date.fromisoformat(
                travel_date
            )

        except ValueError as error:

            raise ValueError(
                "Date de voyage invalide"
            ) from error

        requested_month = parsed.replace(day=1)

    response = {
        "city": city,
        "requested_month": (
            requested_month.isoformat()
            if requested_month else None
        ),
        "status": "unavailable",
        "forecast_available": False,
        "production_ready": False,
        "budget_override": False,
        "source": "AirROI",
        "source_url": "https://www.airroi.com/data-portal"
    }

    db = Path(db)

    if not db.is_file():

        response["reason"] = "warehouse_missing"

        return response

    try:

        with duckdb.connect(
            str(db),
            read_only=True
        ) as con:

            available = {
                row[0]
                for row in con.execute("""
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'forecast'
                """).fetchall()
            }

            required = {
                "model_run",
                "city_month_history",
                "test_city_metrics"
            }

            if not required.issubset(available):

                response["reason"] = (
                    "forecast_schema_missing"
                )

                return response

            sql = """
                SELECT
                    run_id,
                    best_model,
                    target_name,
                    history_start,
                    history_end,
                    test_mae,
                    test_rmse,
                    test_mape
                FROM forecast.model_run
            """

            parameters = []

            if run_id is not None:

                sql += " WHERE run_id = ?"

                parameters.append(run_id)

            sql += """
                ORDER BY history_end DESC, run_id DESC
                LIMIT 1
            """

            rows = con.execute(
                sql,
                parameters
            ).fetchall()

            if not rows:

                response["reason"] = (
                    "experiment_not_found"
                )

                return response

            (
                selected_run,
                model,
                target,
                history_start,
                history_end,
                mae,
                rmse,
                mape
            ) = rows[0]

            history = con.execute("""
                SELECT
                    h.month,
                    h.observations,
                    h.mean_price,
                    h.median_price
                FROM forecast.city_month_history h
                JOIN main.dim_city c USING(city_id)
                WHERE h.run_id = ?
                  AND lower(c.city_name) = lower(?)
                ORDER BY h.month
            """, [
                selected_run, city
            ]).fetchall()

            if not history:

                response["reason"] = (
                    "historical_data_missing"
                )

                return response

            city_metrics = con.execute("""
                SELECT
                    m.observations,
                    m.mae,
                    m.rmse,
                    m.mape
                FROM forecast.test_city_metrics m
                JOIN main.dim_city c USING(city_id)
                WHERE m.run_id = ?
                  AND lower(c.city_name) = lower(?)
            """, [
                selected_run, city
            ]).fetchall()

    except duckdb.Error:

        response["reason"] = "warehouse_query_error"

        return response

    observations = []

    for month, count, mean, median in history:

        observations.append({
            "month": month.isoformat(),
            "observations": count,
            "mean_price": round(mean, 2),
            "median_price": round(median, 2)
        })

    requested = next(
        (
            item for item in observations
            if item["month"]
            == response["requested_month"]
        ),
        None
    )

    response.update({
        "status": "historical_context_available",
        "run_id": selected_run,
        "target": target,
        "currency": "EUR",
        "currency_status": "expected_for_italian_markets",
        "history_start": history_start.isoformat(),
        "history_end": history_end.isoformat(),
        "latest_observation": observations[-1],
        "requested_month_history": requested,
        "monthly_history": observations,
        "experiment": {
            "model": model,
            "test_mae": mae,
            "test_rmse": rmse,
            "test_mape": mape
        },
        "warning": (
            "Statistiques historiques experimentales. "
            "Ne constituent pas un tarif de reservation "
            "ni une prevision future disponible."
        )
    })

    if city_metrics:

        count, city_mae, city_rmse, city_mape = (
            city_metrics[0]
        )

        response["city_test_metrics"] = {
            "observations": count,
            "MAE": city_mae,
            "RMSE": city_rmse,
            "MAPE": city_mape
        }

    return response
