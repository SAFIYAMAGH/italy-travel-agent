"""Demonstration de l'agent enrichi avec AirROI."""

import argparse

from agent.planning_service import (
    plan_with_price_context
)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("city")
    parser.add_argument("days", type=int)
    parser.add_argument("budget", type=float)

    parser.add_argument(
        "--travel-date",
        default=None
    )

    args = parser.parse_args()

    request = {
        "city": args.city,
        "days": args.days,
        "budget_eur": args.budget
    }

    if args.travel_date:

        request["travel_date"] = args.travel_date

    result = plan_with_price_context(request)

    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
