
"""Calcul temporel de la taxe de sejour."""

from datetime import date, timedelta
from decimal import Decimal

MAX_TAXABLE_NIGHTS = {
    "Rome": 10,
    "Florence": 7,
    "Milan": 14
}


def average_nightly_tax(
    tax_lookup, city, start_date, nights, taxable_travelers=1
):
    """Tarif moyen avec periodes et plafonds de taxation."""

    if nights <= 0:
        return None

    if type(taxable_travelers) is not int or taxable_travelers < 1:
        return None

    try:
        departure = date.fromisoformat(start_date)
    except (ValueError, TypeError):
        return None

    city = str(city).strip().title()
    limit = MAX_TAXABLE_NIGHTS.get(city)

    total = Decimal("0")
    nights_by_year = {}

    for i in range(nights):

        current = departure + timedelta(days=i)

        if city == "Rome":
            count = nights_by_year.get(current.year, 0)

            if count >= limit:
                continue

            nights_by_year[current.year] = count + 1

        elif limit is not None and i >= limit:
            break

        rate = tax_lookup(city, current.isoformat())

        if rate is None:
            return None

        total += Decimal(str(rate))

    return float(total * taxable_travelers / nights)
