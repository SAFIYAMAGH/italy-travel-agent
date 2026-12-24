from pathlib import Path

import duckdb
import pytest

from agent import loop, tools_sim

from agent.forecast_tools import get_price_context

from agent.planning_service import (
    plan_with_price_context
)

from agent.schemas import build_result


@pytest.fixture
def forecast_db(tmp_path):

    db = tmp_path / "test_forecast.duckdb"

    schema = (
        Path(__file__).resolve().parent.parent
        / "scripts/sql/forecast_schema.sql"
    )

    with duckdb.connect(str(db)) as con:

        con.execute("""
            CREATE TABLE dim_city (
                city_id INTEGER,
                city_name VARCHAR
            )
        """)

        con.execute("""
            INSERT INTO dim_city VALUES
                (1, 'Rome'),
                (2, 'Florence'),
                (3, 'Milan')
        """)

        con.execute(
            schema.read_text(encoding="utf-8-sig")
        )

        con.execute("""
            INSERT INTO forecast.model_run VALUES (
                'test_run',
                'AirROI public samples',
                'https://www.airroi.com/data-portal',
                'native_rate_avg',
                'baseline_persistence',
                'MAE',
                3,
                1,
                100,
                50,
                50,
                DATE '2026-09-01',
                DATE '2026-10-01',
                10.0,
                15.0,
                8.0,
                'sample_sequence_hash',
                'sample_experiment_hash',
                FALSE
            )
        """)

        con.execute("""
            INSERT INTO forecast.city_month_history VALUES
                ('test_run', 1, DATE '2026-09-01', 20, 150, 140),
                ('test_run', 1, DATE '2026-10-01', 20, 170, 160),
                ('test_run', 2, DATE '2026-10-01', 20, 130, 120),
                ('test_run', 3, DATE '2026-10-01', 20, 110, 100)
        """)

        con.execute("""
            INSERT INTO forecast.test_city_metrics VALUES
                ('test_run', 1, 'baseline_persistence', 20, 12, 18, 9),
                ('test_run', 2, 'baseline_persistence', 15, 10, 15, 8),
                ('test_run', 3, 'baseline_persistence', 15, 8, 12, 7)
        """)

    return db


def test_historical_context(forecast_db):

    result = get_price_context(
        "Rome",
        db=forecast_db
    )

    assert result["status"] == (
        "historical_context_available"
    )

    assert len(result["monthly_history"]) == 2

    assert result["latest_observation"]["mean_price"] == 170

    assert result["experiment"]["model"] == (
        "baseline_persistence"
    )


@pytest.mark.parametrize(
    "alias, expected",
    [
        ("Roma", "Rome"),
        ("Firenze", "Florence"),
        ("Milano", "Milan")
    ]
)
def test_city_aliases(forecast_db, alias, expected):

    result = get_price_context(
        alias,
        db=forecast_db
    )

    assert result["city"] == expected


def test_exact_historical_month(forecast_db):

    result = get_price_context(
        "Rome",
        travel_date="2026-09-15",
        db=forecast_db
    )

    assert result["requested_month_history"][
        "mean_price"
    ] == 150


def test_no_future_prediction(forecast_db):

    result = get_price_context(
        "Rome",
        travel_date="2027-03-15",
        db=forecast_db
    )

    assert result["requested_month_history"] is None

    assert result["forecast_available"] is False


def test_invalid_city(forecast_db):

    with pytest.raises(ValueError):

        get_price_context(
            "Paris",
            db=forecast_db
        )


def test_invalid_date(forecast_db):

    with pytest.raises(ValueError):

        get_price_context(
            "Rome",
            travel_date="date_invalide",
            db=forecast_db
        )


def test_missing_warehouse(tmp_path):

    path = tmp_path / "missing.duckdb"

    result = get_price_context(
        "Rome",
        db=path
    )

    assert result["status"] == "unavailable"

    assert not path.exists()


def test_missing_schema(tmp_path):

    path = tmp_path / "empty.duckdb"

    with duckdb.connect(str(path)):
        pass

    result = get_price_context(
        "Rome",
        db=path
    )

    assert result["reason"] == (
        "forecast_schema_missing"
    )


def test_unknown_experiment(forecast_db):

    result = get_price_context(
        "Rome",
        run_id="unknown_run",
        db=forecast_db
    )

    assert result["status"] == "unavailable"


def test_no_budget_modification(forecast_db):

    result = get_price_context(
        "Rome",
        db=forecast_db
    )

    assert result["budget_override"] is False

    assert result["production_ready"] is False


def test_agent_budget_unchanged(forecast_db):

    request = {
        "city": "Florence",
        "days": 5,
        "budget_eur": 800.0
    }

    original = build_result(
        loop.run(
            request.copy(),
            tools=tools_sim
        )
    )

    enriched = plan_with_price_context(
        request,
        tools=tools_sim,
        forecast_db=forecast_db
    )

    assert enriched.agent_result.status == original.status

    assert enriched.agent_result.total == original.total

    assert enriched.agent_result.within_budget == (
        original.within_budget
    )

    assert enriched.agent_result.breakdown == (
        original.breakdown
    )

    assert enriched.price_context["budget_override"] is False


def test_agent_works_without_forecast(tmp_path):

    result = plan_with_price_context(
        {
            "city": "Florence",
            "days": 5,
            "budget_eur": 800.0
        },
        tools=tools_sim,
        forecast_db=tmp_path / "missing.duckdb"
    )

    assert result.agent_result.status == "success"

    assert result.price_context["status"] == "unavailable"
