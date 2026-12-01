"""Boucle agentique de base (carte SM-04).

Quatre phases : perception, raisonnement, action, evaluation.
Raisonnement PAR REGLES (pas de LLM) sur des outils SIMULES : le LLM et les
vrais outils se brancheront plus tard sans changer la structure de la boucle.
"""
from dataclasses import dataclass, field

from agent import tools_sim as tools

MAX_ITERATIONS = 6          # condition d'arret : trop d'iterations
MAX_TRIES_PER_LEVER = 2     # un levier ne sert que 2 fois
SHARES = {"flight": 0.25, "hotel": 0.50, "activities": 0.15}   # reste = marge
LEVER_FOR = {"flight": "cheaper_flight", "hotel": "cheaper_hotel",
             "activities": "drop_activity"}
REQUIRED = ["city", "days", "budget_eur"]


@dataclass
class State:
    request: dict
    nights: int = 0
    options: dict = field(default_factory=dict)
    plan: dict = field(default_factory=dict)
    costs: dict = field(default_factory=dict)
    lever_tries: dict = field(default_factory=dict)
    history: list = field(default_factory=list)
    status: str = "running"
    message: str = ""


# ---------------------------------------------------------------- perception
def perceive(state: State) -> bool:
    req = state.request
    missing = [k for k in REQUIRED if req.get(k) in (None, "")]
    if missing:
        state.status, state.message = "needs_info", f"Informations manquantes : {', '.join(missing)}"
        return False
    if req["days"] < 2 or req["budget_eur"] <= 0:
        state.status, state.message = "needs_info", "Durée (au moins 2 jours) ou budget invalide"
        return False
    state.nights = req["days"] - 1
    return True


# ------------------------------------------------------------------- levers
def apply_lever(state: State, lever: str):
    """Renvoie le nouveau plan, ou None si le levier n'est plus applicable."""
    plan, budget = state.plan, state.request["budget_eur"]
    new = {"flight": plan["flight"], "hotel": plan["hotel"],
           "activities": list(plan["activities"])}

    if lever == "cheaper_flight":
        cheaper = [f for f in state.options["flights"] if f["price_eur"] < plan["flight"]["price_eur"]]
        if not cheaper:
            return None
        new["flight"] = max(cheaper, key=lambda f: f["price_eur"])   # plus petit changement
        return new

    if lever == "cheaper_hotel":
        others = (plan["flight"]["price_eur"] + sum(a["price_eur"] for a in plan["activities"])
                  + state.costs["parts"]["tax"])
        allowed = (budget - others) / state.nights
        lower = [h for h in state.options["hotels"]
                 if h["price_per_night"] < plan["hotel"]["price_per_night"]]
        if not lower:
            return None
        fits = [h for h in lower if h["price_per_night"] <= allowed]
        new["hotel"] = (max(fits, key=lambda h: h["rating"]) if fits
                        else min(lower, key=lambda h: h["price_per_night"]))
        return new

    if lever == "drop_activity":
        paid = [a for a in plan["activities"] if a["price_eur"] > 0]
        if not paid:
            return None
        worst = max(paid, key=lambda a: a["price_eur"])
        new["activities"] = [a for a in plan["activities"] if a["id"] != worst["id"]]
        return new
    return None


# --------------------------------------------------------------- raisonnement
def reason(state: State, lever: str | None) -> dict:
    """Repartit le budget et decide quoi faire a cette iteration."""
    budget = state.request["budget_eur"]
    allocation = {k: round(budget * v, 2) for k, v in SHARES.items()}
    if lever is None:
        return {"lever": "initial", "allocation": allocation,
                "why": "premier plan : meilleur hôtel, vol pratique, toutes les activités"}
    return {"lever": lever, "allocation": allocation, "why": f"ajustement : {lever}"}


# --------------------------------------------------------------------- action
def act(state: State, decision: dict) -> bool:
    req = state.request
    if not state.options:                                  # premier appel des outils
        for name, fn in [("flights", tools.search_flights), ("hotels", tools.search_hotels),
                         ("activities", tools.search_activities)]:
            res = fn(req["city"])
            if not res["ok"]:
                state.status, state.message = "tool_error", res["error"]
                return False
            state.options[name] = res[name]

    if decision["lever"] == "initial":
        state.plan = {"flight": state.options["flights"][0],
                      "hotel": max(state.options["hotels"], key=lambda h: h["rating"]),
                      "activities": list(state.options["activities"])}
    else:
        state.plan = apply_lever(state, decision["lever"])
        state.lever_tries[decision["lever"]] = state.lever_tries.get(decision["lever"], 0) + 1

    res = tools.compute_budget(state.plan["flight"]["price_eur"],
                               state.plan["hotel"]["price_per_night"], state.nights,
                               [a["price_eur"] for a in state.plan["activities"]], req["city"])
    state.costs = res
    return True


# ----------------------------------------------------------------- evaluation
def minimum_cost(state: State) -> float:
    o = state.options
    return round(min(f["price_eur"] for f in o["flights"])
                 + min(h["price_per_night"] for h in o["hotels"]) * state.nights
                 + state.costs["parts"]["tax"], 2)


def evaluate(state: State, decision: dict):
    """Renvoie (termine, levier_suivant_ou_None)."""
    budget, total = state.request["budget_eur"], state.costs["total"]
    prev = state.history[-1]["total"] if state.history else None

    if total <= budget:
        state.status, state.message = "success", f"Plan conforme : {total} € pour un budget de {budget} €"
        return True, None
    if minimum_cost(state) > budget:
        state.status = "impossible"
        state.message = (f"Impossible : le minimum atteignable est {minimum_cost(state)} € "
                         f"pour un budget de {budget} €")
        return True, None
    if prev is not None and total >= prev:
        state.status, state.message = "stagnation", "Le coût ne baisse plus"
        return True, None

    gaps = {k: state.costs["parts"][k] - decision["allocation"][k] for k in SHARES}
    for comp in sorted(gaps, key=gaps.get, reverse=True):          # cause d'abord
        lever = LEVER_FOR[comp]
        if state.lever_tries.get(lever, 0) < MAX_TRIES_PER_LEVER and apply_lever(state, lever):
            return False, lever
    state.status, state.message = "impossible", f"Plus aucun levier : {total} € pour {budget} €"
    return True, None


# ---------------------------------------------------------------------- boucle
def run(request: dict) -> State:
    state = State(request=request)
    if not perceive(state):
        return state
    lever = None
    for i in range(1, MAX_ITERATIONS + 1):
        decision = reason(state, lever)
        if not act(state, decision):
            return state
        done, lever = evaluate(state, decision)
        state.history.append({"n": i, "lever": decision["lever"],
                              "total": state.costs["total"],
                              "gap": round(state.costs["total"] - request["budget_eur"], 2),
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
    report(run({"city": "florence", "days": 5, "budget_eur": 800}))
