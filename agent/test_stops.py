"""Conditions d'arret de la boucle (SM-13) et sortie JSON validee."""
import json

import pytest
from pydantic import ValidationError

from agent import loop, schemas, tools_sim
from agent.loop import run


class FlakyFlights:
    """Outils simules dont search_flights echoue `failures` fois avec API_ERROR."""
    tourist_tax = staticmethod(tools_sim.tourist_tax)
    search_hotels = staticmethod(tools_sim.search_hotels)
    search_activities = staticmethod(tools_sim.search_activities)
    compute_budget = staticmethod(tools_sim.compute_budget)

    def __init__(self, failures):
        self.failures, self.calls = failures, 0

    def search_flights(self, **kwargs):
        self.calls += 1
        if self.calls <= self.failures:
            return {"error": "API_ERROR"}
        return tools_sim.search_flights(**kwargs)


def test_blocage_apres_3_erreurs_d_outil():
    tools = FlakyFlights(failures=99)
    s = run({"city": "Florence", "days": 5, "budget_eur": 800}, tools=tools)
    assert s.status == "blocked" and s.tool_errors == 3 and tools.calls == 3


def test_erreur_passagere_puis_reprise():
    tools = FlakyFlights(failures=2)
    s = run({"city": "Florence", "days": 5, "budget_eur": 800}, tools=tools)
    assert s.status == "success" and s.tool_errors == 2


def test_erreur_definitive_pas_de_nouvel_essai():
    s = run({"city": "Naples", "days": 5, "budget_eur": 800})
    assert s.status == "tool_error" and s.tool_errors == 0


def test_leviers_epuises_distinct_de_impossible(monkeypatch):
    monkeypatch.setattr(loop, "MAX_TRIES_PER_LEVER", 0)        # plus aucun levier autorise
    s = run({"city": "Florence", "days": 5, "budget_eur": 400})
    assert s.status == "levers_exhausted"                      # le plan minimal tient pourtant dans 400 EUR


def test_budget_trop_bas_reste_impossible():
    assert run({"city": "Florence", "days": 5, "budget_eur": 200}).status == "impossible"


# ------------------------------------------------------------- JSON valide
def test_json_succes_avec_sources():
    s = run({"city": "Florence", "days": 5, "budget_eur": 800})
    data = json.loads(schemas.result_json(s))
    assert data["status"] == "success" and data["within_budget"] is True
    assert data["flight"]["source_id"] and data["hotel"]["source_id"]
    assert len(data["iterations"]) == len(s.history)


def test_json_sans_plan():
    data = json.loads(schemas.result_json(run({"city": "Florence", "days": 5})))
    assert data["status"] == "needs_info" and data["flight"] is None and data["iterations"] == []


def test_statut_inconnu_refuse():
    with pytest.raises(ValidationError):
        schemas.AgentResult(status="n_importe_quoi", message="x")


def test_prix_negatif_refuse():
    with pytest.raises(ValidationError):
        schemas.Flight(flight_id="x", airport="FLR", price_eur=-5, source_id="s", is_simulated=True)
