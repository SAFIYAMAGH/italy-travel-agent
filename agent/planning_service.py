"""Service de planification enrichi avec les statistiques AirROI."""

from pydantic import BaseModel

from agent import loop, tools_real

from agent.schemas import (
    AgentResult,
    build_result
)

from agent.forecast_tools import (
    DB,
    get_price_context
)


class EnrichedAgentResult(BaseModel):

    agent_result: AgentResult

    price_context: dict | None = None


def plan_with_price_context(
    request,
    *,
    tools=None,
    forecast_db=DB,
    forecast_run_id=None
):

    request = dict(request)

    travel_date = request.get("travel_date")

    selected_tools = (
        tools_real if tools is None else tools
    )

    # Agent d'origine : logique de budget inchangee.

    state = loop.run(
        request,
        tools=selected_tools
    )

    result = build_result(state)

    context = None

    if result.city:

        try:

            context = get_price_context(
                city=result.city,
                travel_date=travel_date,
                run_id=forecast_run_id,
                db=forecast_db
            )

        except ValueError:

            context = {
                "status": "unavailable",
                "reason": "invalid_price_context_request",
                "forecast_available": False,
                "production_ready": False,
                "budget_override": False
            }

    return EnrichedAgentResult(
        agent_result=result,
        price_context=context
    )
