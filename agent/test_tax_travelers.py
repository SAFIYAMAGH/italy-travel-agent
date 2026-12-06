import pytest

from agent.loop import State, perceive, _price
from agent import tools_real, tools_sim


@pytest.mark.skipif(
    not tools_real.DB.exists(),
    reason="Entrepot DuckDB absent"
)
@pytest.mark.parametrize(
    "city,start_date,nights,travelers,expected",
    [
        ("Milan", "2026-12-29", 5, 2, 76.20),
        ("Florence", "2027-02-01", 10, 3, 126.00),
        ("Rome", "2027-02-01", 12, 2, 120.00),
        ("Milan", "2027-02-01", 16, 4, 268.80),
    ]
)
def test_taxe_plusieurs_voyageurs(
    city, start_date, nights, travelers, expected
):
    state = State(
        request={
            "city": city,
            "days": nights + 1,
            "budget_eur": 3000,
            "start_date": start_date,
            "taxable_travelers": travelers
        },
        tools=tools_real
    )

    assert perceive(state) is True

    costs = _price(state, 100, 50, 0)

    assert costs["breakdown"]["tax"] == pytest.approx(expected)


@pytest.mark.parametrize(
    "travelers", [-1, 0, 1.5, "abc", True]
)
def test_nombre_voyageurs_invalide(travelers):

    state = State(
        request={
            "city": "Florence",
            "days": 5,
            "budget_eur": 800,
            "start_date": "2027-02-01",
            "taxable_travelers": travelers
        },
        tools=tools_sim
    )

    assert perceive(state) is False
    assert state.status == "needs_info"


def test_voyageurs_sans_date():

    state = State(
        request={
            "city": "Florence",
            "days": 5,
            "budget_eur": 800,
            "taxable_travelers": 2
        },
        tools=tools_sim
    )

    assert perceive(state) is False
    assert state.status == "needs_info"
