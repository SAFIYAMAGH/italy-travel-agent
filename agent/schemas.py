"""Sortie JSON validee de l'agent (SM-13), schema Pydantic.

build_result(state) transforme l'etat final de la boucle en AgentResult ; si un champ est
invalide (statut inconnu, prix negatif...), Pydantic leve ValidationError au lieu de laisser
partir un JSON faux. Chaque element du plan garde sa source (source_id, is_simulated).
"""
from typing import Literal, Optional

from pydantic import BaseModel, Field

Status = Literal["success", "needs_info", "tool_error", "blocked", "impossible",
                 "levers_exhausted", "stagnation", "max_iterations"]


class Flight(BaseModel):
    flight_id: str
    airport: str
    price_eur: float = Field(ge=0)
    source_id: str
    is_simulated: bool


class Hotel(BaseModel):
    listing_id: int
    name: str
    neighbourhood: str
    price_per_night: float = Field(ge=0)
    dist_center_km: float = Field(ge=0)
    source_id: str
    is_simulated: bool


class Activity(BaseModel):
    name: str
    price_eur: float = Field(ge=0)
    price_source_id: str
    indoor: bool


class Breakdown(BaseModel):
    flight: float
    hotel: float
    activities: float
    tax: float


class Iteration(BaseModel):
    n: int = Field(ge=1)
    lever: str
    total: float
    gap: float
    hotel: str
    flight: float
    n_activities: int = Field(ge=0)


class AgentResult(BaseModel):
    status: Status
    message: str
    city: Optional[str] = None
    days: Optional[int] = None
    budget_eur: Optional[float] = None
    total: Optional[float] = None
    within_budget: Optional[bool] = None
    flight: Optional[Flight] = None
    hotel: Optional[Hotel] = None
    activities: list[Activity] = []
    breakdown: Optional[Breakdown] = None
    iterations: list[Iteration] = []


def build_result(state) -> AgentResult:
    plan, costs, req = state.plan, state.costs, state.request
    return AgentResult(
        status=state.status, message=state.message,
        city=req.get("city"), days=req.get("days"), budget_eur=req.get("budget_eur"),
        total=costs.get("total"), within_budget=costs.get("within_budget"),
        flight=plan.get("flight"), hotel=plan.get("hotel"),
        activities=plan.get("activities", []), breakdown=costs.get("breakdown"),
        iterations=state.history)


def result_json(state) -> str:
    """JSON valide pret a etre renvoye par le backend (EK-14)."""
    return build_result(state).model_dump_json(indent=2)
