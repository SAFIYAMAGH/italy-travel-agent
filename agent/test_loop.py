import inspect
import json
from pathlib import Path

from agent import loop, tools_sim
from agent.loop import run

CONTRACT = json.loads((Path(__file__).resolve().parents[1] / "docs" / "contract.json")
                      .read_text(encoding="utf-8-sig"))["tools"]


# ---------------------------------------------------------------- la boucle
def test_exemple_florence_800():
    s = run({"city": "Florence", "days": 5, "budget_eur": 800})
    assert s.status == "success"
    assert s.history[0]["gap"] > 0              # le premier plan dépasse le budget
    assert s.costs["total"] <= 800              # puis la boucle ajuste
    assert len(s.history) >= 2


def test_ville_en_minuscules_acceptee():
    assert run({"city": "florence", "days": 5, "budget_eur": 800}).status == "success"


def test_plusieurs_leviers():
    s = run({"city": "Florence", "days": 5, "budget_eur": 400})
    assert s.status == "success"
    assert len({h["lever"] for h in s.history}) >= 3
    assert s.costs["total"] <= 400


def test_budget_impossible():
    assert run({"city": "Florence", "days": 5, "budget_eur": 200}).status == "impossible"


def test_information_manquante():
    assert run({"city": "Florence", "days": 5}).status == "needs_info"


def test_duree_invalide():
    assert run({"city": "Florence", "days": 1, "budget_eur": 800}).status == "needs_info"


def test_ville_invalide():
    s = run({"city": "Naples", "days": 5, "budget_eur": 800})
    assert s.status == "tool_error" and "INVALID_CITY" in s.message


def test_ville_valide_sans_donnees_simulees():
    s = run({"city": "Rome", "days": 5, "budget_eur": 800})
    assert s.status == "tool_error" and "NO_RESULT" in s.message


def test_chaque_levier_au_plus_deux_fois():
    s = run({"city": "Florence", "days": 5, "budget_eur": 400})
    assert all(n <= loop.MAX_TRIES_PER_LEVER for n in s.lever_tries.values())


def test_budget_deja_respecte_une_seule_iteration():
    s = run({"city": "Florence", "days": 5, "budget_eur": 2000})
    assert s.status == "success" and len(s.history) == 1


# ------------------------------------------------- arrêts forcés (faux outil)
_REAL_COMPUTE_BUDGET = tools_sim.compute_budget      # référence gardée avant le remplacement


def _fake_budget(totals):
    """compute_budget truqué : renvoie les totaux imposés (sauf le calcul du plancher)."""
    it = iter(totals)

    def fake(flight, hotel_per_night, nights, activities_total, tourist_tax_per_night, cap):
        if activities_total == 0.0:                       # sonde du coût minimum
            return _REAL_COMPUTE_BUDGET(flight, hotel_per_night, nights,
                                        activities_total, tourist_tax_per_night, cap)
        t = next(it)
        return {"total": t, "breakdown": {"flight": 0.0, "hotel": 0.0, "activities": 0.0, "tax": 16.0},
                "within_budget": t <= cap, "gap": round(t - cap, 2)}
    return fake


def test_stagnation(monkeypatch):
    monkeypatch.setattr(loop.tools, "compute_budget", _fake_budget([1000.0, 1000.0]))
    s = run({"city": "Florence", "days": 5, "budget_eur": 800})
    assert s.status == "stagnation" and len(s.history) == 2


def test_max_iterations(monkeypatch):
    monkeypatch.setattr(loop.tools, "compute_budget",
                        _fake_budget([1000.0 - 10 * i for i in range(10)]))
    s = run({"city": "Florence", "days": 5, "budget_eur": 800})
    assert s.status == "max_iterations" and len(s.history) == loop.MAX_ITERATIONS


# ----------------------------------------- conformité au contrat d'interface
def test_signatures_conformes_au_contrat():
    for name in ["search_flights", "search_hotels", "search_activities", "compute_budget"]:
        params = list(inspect.signature(getattr(tools_sim, name)).parameters)
        assert params == list(CONTRACT[name]["input"]), name


def test_sorties_conformes_au_contrat():
    f = tools_sim.search_flights("TUN", "Florence", 12, 14, 300)["options"][0]
    h = tools_sim.search_hotels("Florence", 4, 200, None)["options"][0]
    a = tools_sim.search_activities("Florence", ["culture"], 10)["options"][0]
    b = tools_sim.compute_budget(180.0, 95.0, 4, 120.0, 4.0, 800)
    assert set(f) == set(CONTRACT["search_flights"]["output"]["options"][0])
    assert set(h) == set(CONTRACT["search_hotels"]["output"]["options"][0])
    assert set(a) == set(CONTRACT["search_activities"]["output"]["options"][0])
    assert set(b) == set(CONTRACT["compute_budget"]["output"])
    assert set(b["breakdown"]) == set(CONTRACT["compute_budget"]["output"]["breakdown"])


def test_regle_source_id_et_is_simulated():
    for opt in (tools_sim.search_flights("TUN", "Florence", 12, 14, 300)["options"]
                + tools_sim.search_hotels("Florence", 4, 200, None)["options"]):
        assert opt["source_id"] and opt["is_simulated"] is True


def test_codes_d_erreur_dans_le_contrat():
    assert tools_sim.search_flights("TUN", "Naples", 12, 14, 300)["error"] in CONTRACT["search_flights"]["errors"]
    assert tools_sim.search_hotels("Rome", 4, 200, None)["error"] in CONTRACT["search_hotels"]["errors"]
    assert tools_sim.search_activities("Naples", [], 10)["error"] in CONTRACT["search_activities"]["errors"]


def test_filtre_prix_max_des_hotels():
    opts = tools_sim.search_hotels("Florence", 4, 100, None)["options"]
    assert opts and all(o["price_per_night"] <= 100 for o in opts)
