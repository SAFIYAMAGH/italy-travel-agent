import pytest

from agent.loop import State, perceive
from agent import tools_real


pytestmark = pytest.mark.skipif(
    not tools_real.DB.exists(),
    reason="Entrepot DuckDB absent"
)


@pytest.mark.parametrize(
    "start_date, expected_tax, expected_month",
    [
        ("2026-12-15", 9.5, 12),
        ("2027-02-15", 4.8, 2),
    ]
)
def test_taxe_milan_selon_date(
    start_date, expected_tax, expected_month
):
    state = State(
        request={
            "city": "Milan",
            "days": 5,
            "budget_eur": 800,
            "start_date": start_date
        },
        tools=tools_real
    )

    assert perceive(state) is True
    assert state.tax == expected_tax
    assert state.request["month"] == expected_month
    assert state.nights == 4


def test_date_invalide():
    state = State(
        request={
            "city": "Milan",
            "days": 5,
            "budget_eur": 800,
            "start_date": "abc"
        },
        tools=tools_real
    )

    assert perceive(state) is False
    assert state.status == "needs_info"


def test_date_hors_couverture():
    state = State(
        request={
            "city": "Milan",
            "days": 5,
            "budget_eur": 800,
            "start_date": "2026-02-01"
        },
        tools=tools_real
    )

    assert perceive(state) is False
    assert state.status == "tool_error"
