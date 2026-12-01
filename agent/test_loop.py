from agent.loop import run


def test_exemple_florence_800():
    s = run({"city": "florence", "days": 5, "budget_eur": 800})
    assert s.status == "success"
    assert s.history[0]["gap"] > 0              # le premier plan dépasse le budget
    assert s.costs["total"] <= 800              # puis la boucle ajuste
    assert len(s.history) >= 2


def test_plusieurs_leviers():
    s = run({"city": "florence", "days": 5, "budget_eur": 400})
    assert s.status == "success"
    assert len({h["lever"] for h in s.history}) >= 3
    assert s.costs["total"] <= 400


def test_budget_impossible():
    s = run({"city": "florence", "days": 5, "budget_eur": 200})
    assert s.status == "impossible"


def test_information_manquante():
    s = run({"city": "florence", "days": 5})
    assert s.status == "needs_info"


def test_ville_inconnue():
    s = run({"city": "naples", "days": 5, "budget_eur": 800})
    assert s.status == "tool_error"
