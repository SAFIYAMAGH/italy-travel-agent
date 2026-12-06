"""Boucle agentique de base (carte SM-04).

Quatre phases : perception, raisonnement, action, evaluation.
Raisonnement PAR REGLES (pas de LLM) sur des outils SIMULES alignes sur
docs/contract.json. Regle du contrat : la boucle ne calcule jamais le budget,
elle lit total / gap / within_budget renvoyes par compute_budget.
"""
from dataclasses import dataclass, field
from datetime import date

from agent import tools_sim
from agent.tax_utils import average_nightly_tax

tools = tools_sim   # alias historique : les tests modifient loop.tools

ORIGIN = "TUN"
MAX_ITERATIONS = 6          # condition d'arret : trop d'iterations
MAX_TRIES_PER_LEVER = 2     # un levier ne sert que 2 fois
MAX_TOOL_ERRORS = 3         # condition d'arret : 3 erreurs d'outil passageres = blocage
TRANSIENT_ERRORS = {"API_ERROR"}   # erreurs qui meritent un nouvel essai
SHARES = {"flight": 0.25, "hotel": 0.50, "activities": 0.15}   # reste = marge
LEVER_FOR = {"flight": "cheaper_flight", "hotel": "cheaper_hotel",
             "activities": "drop_activity"}
REQUIRED = ["city", "days", "budget_eur"]
DEFAULT_MONTH = 12           # provisoire : sera deduit de la date de depart
DEFAULT_DAYS_BEFORE = 14     # provisoire : delai de reservation par defaut


@dataclass
class State:
    request: dict
    nights: int = 0
    tax: float = 0.0
    options: dict = field(default_factory=dict)
    plan: dict = field(default_factory=dict)
    costs: dict = field(default_factory=dict)
    lever_tries: dict = field(default_factory=dict)
    history: list = field(default_factory=list)
    status: str = "running"
    message: str = ""
    tools: object = None        # module outils (simules par defaut)
    tool_errors: int = 0        # erreurs d'outil passageres deja rencontrees


# ---------------------------------------------------------------- perception


def perceive(state: State) -> bool:
    req = state.request

    missing = [k for k in REQUIRED if req.get(k) in (None, "")]

    if missing:
        state.status = "needs_info"
        state.message = f"Informations manquantes : {', '.join(missing)}"
        return False

    if req["days"] < 2 or req["budget_eur"] <= 0:
        state.status = "needs_info"
        state.message = "Duree ou budget invalide"
        return False

    req["city"] = str(req["city"]).strip().capitalize()

    state.nights = req["days"] - 1

    start_date = req.get("start_date")
    taxable_travelers = req.get("taxable_travelers", 1)

    if type(taxable_travelers) is not int or taxable_travelers < 1:
        state.status = "needs_info"
        state.message = "Nombre de voyageurs taxables invalide"
        return False

    if start_date is None and "taxable_travelers" in req:
        state.status = "needs_info"
        state.message = "Date de depart obligatoire"
        return False

    if start_date is not None:
        try:
            departure = date.fromisoformat(start_date)

            if departure.isoformat() != start_date:
                raise ValueError("Format de date invalide")

        except (ValueError, TypeError):
            state.status = "needs_info"
            state.message = "Date de depart invalide : YYYY-MM-DD"
            return False

        req["month"] = departure.month

        tax = average_nightly_tax(
            state.tools.tourist_tax,
            req["city"],
            start_date,
            state.nights,
            taxable_travelers
        )

    else:
        tax = state.tools.tourist_tax(req["city"])

    if tax is None:
        state.status = "tool_error"
        state.message = "Taxe de sejour introuvable pour " + req["city"]
        return False

    state.tax = tax
    return True


# ------------------------------------------------------------------- levers
def apply_lever(state: State, lever: str):
    """Renvoie le nouveau plan, ou None si le levier n'est plus applicable."""
    plan = state.plan
    new = {"flight": plan["flight"], "hotel": plan["hotel"],
           "activities": list(plan["activities"])}

    if lever == "cheaper_flight":
        cheaper = [f for f in state.options["flights"] if f["price_eur"] < plan["flight"]["price_eur"]]
        if not cheaper:
            return None
        new["flight"] = max(cheaper, key=lambda f: f["price_eur"])   # plus petit changement
        return new

    if lever == "cheaper_hotel":
        gap = state.costs["gap"]                       # lu dans compute_budget, pas calculé ici
        allowed = plan["hotel"]["price_per_night"] - gap / state.nights
        lower = [h for h in state.options["hotels"]
                 if h["price_per_night"] < plan["hotel"]["price_per_night"]]
        if not lower:
            return None
        fits = [h for h in lower if h["price_per_night"] <= allowed]
        new["hotel"] = (min(fits, key=lambda h: h["dist_center_km"]) if fits
                        else min(lower, key=lambda h: h["price_per_night"]))
        return new

    if lever == "drop_activity":
        paid = [a for a in plan["activities"] if a["price_eur"] > 0]
        if not paid:
            return None
        worst = max(paid, key=lambda a: a["price_eur"])
        new["activities"] = [a for a in plan["activities"] if a["name"] != worst["name"]]
        return new
    return None


# --------------------------------------------------------------- raisonnement
def reason(state: State, lever: str | None) -> dict:
    """Repartit le budget et decide quoi faire a cette iteration."""
    cap = state.request["budget_eur"]
    allocation = {k: round(cap * v, 2) for k, v in SHARES.items()}
    if lever is None:
        return {"lever": "initial", "allocation": allocation,
                "why": "premier plan : hôtel le plus central, vol pratique, toutes les activités"}
    return {"lever": lever, "allocation": allocation, "why": f"ajustement : {lever}"}


# --------------------------------------------------------------------- action
def _load_options(state: State) -> bool:
    req = state.request
    calls = [
        ("flights", "search_flights", lambda: state.tools.search_flights(
            origin=ORIGIN, city=req["city"], month=req.get("month", DEFAULT_MONTH),
            days_before_booking=req.get("days_before_booking", DEFAULT_DAYS_BEFORE),
            max_price=req["budget_eur"])),
        ("hotels", "search_hotels", lambda: state.tools.search_hotels(
            city=req["city"], nights=state.nights,
            max_price_per_night=req["budget_eur"] / state.nights, neighbourhood=None)),
        ("activities", "search_activities", lambda: state.tools.search_activities(
            city=req["city"], preferences=req.get("preferences", ["culture"]), n=10)),
    ]
    for key, tool_name, call in calls:
        while True:
            res = call()
            if "error" not in res:
                break
            if res["error"] in TRANSIENT_ERRORS:           # erreur passagere : on retente
                state.tool_errors += 1
                if state.tool_errors >= MAX_TOOL_ERRORS:
                    state.status = "blocked"
                    state.message = (f"Bloqué après {state.tool_errors} erreurs d'outil "
                                     f"(dernière : {tool_name} : {res['error']})")
                    return False
                continue
            state.status, state.message = "tool_error", f"{tool_name} : {res['error']}"
            return False
        state.options[key] = res["options"]
    return True


def _price(state: State, flight, hotel_per_night, activities_total):
    return state.tools.compute_budget(flight=flight, hotel_per_night=hotel_per_night,
                                nights=state.nights, activities_total=activities_total,
                                tourist_tax_per_night=state.tax,
                                cap=state.request["budget_eur"])


def act(state: State, decision: dict) -> bool:
    if not state.options and not _load_options(state):
        return False

    if decision["lever"] == "initial":
        state.plan = {"flight": state.options["flights"][0],
                      "hotel": min(state.options["hotels"], key=lambda h: h["dist_center_km"]),
                      "activities": list(state.options["activities"])}
    else:
        state.plan = apply_lever(state, decision["lever"])
        state.lever_tries[decision["lever"]] = state.lever_tries.get(decision["lever"], 0) + 1

    state.costs = _price(state, state.plan["flight"]["price_eur"],
                         state.plan["hotel"]["price_per_night"],
                         sum(a["price_eur"] for a in state.plan["activities"]))
    return True


# ----------------------------------------------------------------- evaluation
def minimum_cost(state: State) -> dict:
    """Coût du plan le moins cher possible, calculé par compute_budget."""
    o = state.options
    return _price(state, min(f["price_eur"] for f in o["flights"]),
                  min(h["price_per_night"] for h in o["hotels"]), 0.0)


def evaluate(state: State, decision: dict):
    """Renvoie (termine, levier_suivant_ou_None)."""
    cap, c = state.request["budget_eur"], state.costs
    prev = state.history[-1]["total"] if state.history else None

    if c["within_budget"]:
        state.status, state.message = "success", f"Plan conforme : {c['total']} € pour un budget de {cap} €"
        return True, None
    floor = minimum_cost(state)
    if not floor["within_budget"]:
        state.status = "impossible"
        state.message = f"Impossible : le minimum atteignable est {floor['total']} € pour un budget de {cap} €"
        return True, None
    if prev is not None and c["total"] >= prev:
        state.status, state.message = "stagnation", "Le coût ne baisse plus"
        return True, None

    gaps = {k: c["breakdown"][k] - decision["allocation"][k] for k in SHARES}
    for comp in sorted(gaps, key=gaps.get, reverse=True):          # cause d'abord
        lever = LEVER_FOR[comp]
        if state.lever_tries.get(lever, 0) < MAX_TRIES_PER_LEVER and apply_lever(state, lever):
            return False, lever
    state.status = "levers_exhausted"       # un plan moins cher existe, mais aucun levier n'y mene
    state.message = (f"Plus aucun levier applicable : {c['total']} € pour {cap} € "
                     f"(le plan minimal coûte {floor['total']} €)")
    return True, None


# ---------------------------------------------------------------------- boucle
def run(request: dict, tools=None) -> State:
    state = State(request=request, tools=tools or globals()["tools"])
    if not perceive(state):
        return state
    lever = None
    for i in range(1, MAX_ITERATIONS + 1):
        decision = reason(state, lever)
        if not act(state, decision):
            return state
        done, lever = evaluate(state, decision)
        state.history.append({"n": i, "lever": decision["lever"],
                              "total": state.costs["total"], "gap": state.costs["gap"],
                              "hotel": state.plan["hotel"]["name"],
                              "flight": state.plan["flight"]["price_eur"],
                              "n_activities": len(state.plan["activities"])})
        if done:
            return state
    state.status = "max_iterations"
    state.message = f"Arrêt après {MAX_ITERATIONS} itérations sans plan conforme"
    return state


def report(state: State) -> None:
    print(f"Demande : {state.request}")
    for h in state.history:
        print(f"  it.{h['n']} [{h['lever']:<14}] total {h['total']:>7.2f} € "
              f"(écart {h['gap']:+.2f}) | {h['hotel']} | vol {h['flight']:.0f} € "
              f"| {h['n_activities']} activités")
    print(f"Résultat : {state.status} - {state.message}")


if __name__ == "__main__":
    report(run({"city": "Florence", "days": 5, "budget_eur": 800}))
