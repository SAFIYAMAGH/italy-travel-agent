import pytest

from agent.loop import State, perceive, _price
from agent import tools_real

pytestmark = pytest.mark.skipif(
    not tools_real.DB.exists(),
    reason="Entrepot DuckDB absent"
)


@pytest.mark.parametrize(
    "city,start_date,nights,expected",
    [
        ("Milan", "2026-12-29", 5, 38.10),
        ("Florence", "2027-02-01", 10, 42.00),
        ("Rome", "2027-02-01", 12, 60.00),
        ("Milan", "2027-02-01", 16, 67.20),
        ("Rome", "2026-12-25", 12, 72.00),
    ]
)
def test_calcul_taxe_sejour(city, start_date, nights, expected):

    state = State(
        request={
            "city": city,
            "days": nights + 1,
            "budget_eur": 2000,
            "start_date": start_date
        },
        tools=tools_real
    )

    assert perceive(state) is True

    costs = _price(state, 100, 50, 0)

    assert costs["breakdown"]["tax"] == pytest.approx(expected)
