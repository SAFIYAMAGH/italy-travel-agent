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


# ---- conditions d'arrêt et cas limites (étape 9, option B) ----
from agent import loop, tools_sim


def _fake_budget(totals):
    """Remplace compute_budget : renvoie les totaux imposés, dans l'ordre."""
    it = iter(totals)

    def fake(flight_eur, hotel_per_night, nights, activity_prices, city):
        t = next(it)
        return {"ok": True, "total": t, "is_simulated": True,
                "parts": {"flight": 0.0, "hotel": 0.0, "activities": 0.0, "tax": 16.0}}
    return fake


def test_stagnation(monkeypatch):
    monkeypatch.setattr(loop.tools, "compute_budget", _fake_budget([1000.0, 1000.0]))
    s = run({"city": "florence", "days": 5, "budget_eur": 800})
    assert s.status == "stagnation"
    assert len(s.history) == 2


def test_max_iterations(monkeypatch):
    monkeypatch.setattr(loop.tools, "compute_budget",
                        _fake_budget([1000.0 - 10 * i for i in range(10)]))
    s = run({"city": "florence", "days": 5, "budget_eur": 800})
    assert s.status == "max_iterations"
    assert len(s.history) == loop.MAX_ITERATIONS


def test_chaque_levier_au_plus_deux_fois():
    s = run({"city": "florence", "days": 5, "budget_eur": 400})
    assert all(n <= loop.MAX_TRIES_PER_LEVER for n in s.lever_tries.values())


def test_budget_deja_respecte_une_seule_iteration():
    s = run({"city": "florence", "days": 5, "budget_eur": 2000})
    assert s.status == "success"
    assert len(s.history) == 1


def test_outils_marquent_is_simulated():
    for res in (tools_sim.search_flights("florence"), tools_sim.search_hotels("florence"),
                tools_sim.search_activities("florence"), tools_sim.search_flights("naples")):
        assert res["is_simulated"] is True


def test_duree_invalide():
    s = run({"city": "florence", "days": 1, "budget_eur": 800})
    assert s.status == "needs_info"
