"""Outils REELS de l'agent (SM-12) : memes signatures que tools_sim.py, donnees lues dans l'entrepot.
Erreurs : {"error": "CODE"} avec un code de la liste "errors" du contrat v1.1.
Connexion en lecture seule : impossible tant qu'un script ecrit dans l'entrepot."""
from datetime import date, timedelta
from pathlib import Path

import duckdb

try:
    from agent.tools_sim import compute_budget  # noqa: F401  (calcul deterministe)
except ImportError:
    from tools_sim import compute_budget  # noqa: F401

DB = Path(__file__).resolve().parent.parent / "data" / "warehouse.duckdb"
CITIES = ["Rome", "Florence", "Milan"]
BOOKING_DELAYS = [3, 7, 14, 21, 30, 45, 60, 90]
MIN_GUESTS, MIN_REVIEWS, MIN_SCORE, N_HOTELS = 2, 10, 4.5, 30
N_CHEAP = 10   # on garde aussi les moins chers, sinon le plancher de prix est faux
MAX_WEATHER_DAYS = 15


def _query(sql, params=()):
    con = duckdb.connect(str(DB), read_only=True)
    try:
        return con.execute(sql, list(params)).fetchall()
    finally:
        con.close()


def _city(city):
    c = str(city).strip().title()
    return c if c in CITIES else None


def search_flights(origin: str, city: str, month: int, days_before_booking: int,
                   max_price: float) -> dict:
    city = _city(city)
    if city is None:
        return {"error": "INVALID_CITY"}
    delay = min(BOOKING_DELAYS, key=lambda d: abs(d - days_before_booking))
    rows = _query("""
        SELECT f.flight_id, f.airport, f.price_eur, f.travel_month, f.days_before_booking,
               f.source_id, f.is_simulated
        FROM fact_flight_price f JOIN dim_city c USING (city_id)
        WHERE c.city_name = ? AND f.origin = ? AND f.travel_month = ?
          AND f.days_before_booking = ? AND f.price_eur <= ?
        ORDER BY f.price_eur DESC""", [city, origin, month, delay, max_price])
    options = [{"flight_id": r[0], "airport": r[1], "price_eur": r[2], "travel_month": r[3],
                "days_before_booking": r[4], "source_id": r[5], "is_simulated": bool(r[6])}
               for r in rows]
    return {"options": options} if options else {"error": "NO_RESULT"}


def search_hotels(city: str, nights: int, max_price_per_night: float,
                  neighbourhood: str | None = None) -> dict:
    city = _city(city)
    if city is None:
        return {"error": "INVALID_CITY"}
    where = ["c.city_name = ?", "l.price_per_night <= ?", "l.minimum_nights <= ?",
             "l.accommodates >= ?", "l.n_reviews >= ?", "l.review_score >= ?"]
    params = [city, max_price_per_night, nights, MIN_GUESTS, MIN_REVIEWS, MIN_SCORE]
    if neighbourhood is not None:
        where.append("n.name = ?")
        params.append(neighbourhood)
    rows = _query(f"""
        WITH base AS (
            SELECT l.listing_id AS listing_id, l.name AS name, n.name AS neighbourhood,
                   l.price_per_night AS price_per_night, l.lat AS lat, l.lon AS lon,
                   l.dist_center_km AS dist_center_km, l.review_score AS review_score,
                   l.source_id AS source_id, l.is_simulated AS is_simulated
            FROM fact_listing_price l
            JOIN dim_city c USING (city_id)
            JOIN dim_neighbourhood n ON n.neighbourhood_id = l.neighbourhood_id
            WHERE {" AND ".join(where)}
        ),
        near AS (SELECT * FROM base ORDER BY dist_center_km ASC, review_score DESC LIMIT {N_HOTELS}),
        cheap AS (SELECT * FROM base ORDER BY price_per_night ASC, dist_center_km ASC LIMIT {N_CHEAP}),
        merged AS (SELECT * FROM near UNION SELECT * FROM cheap)
        SELECT listing_id, name, neighbourhood, price_per_night, lat, lon, dist_center_km,
               source_id, is_simulated
        FROM merged ORDER BY price_per_night DESC""", params)
    options = [{"listing_id": r[0], "name": r[1], "neighbourhood": r[2], "price_per_night": r[3],
                "lat": r[4], "lon": r[5], "dist_center_km": r[6], "source_id": r[7],
                "is_simulated": bool(r[8])} for r in rows]
    return {"options": options} if options else {"error": "NO_RESULT"}


def get_distance(from_neighbourhood: str, to_poi_id: str) -> dict:
    rows = _query("""
        SELECT t.minutes, t.method
        FROM fact_transit_time t JOIN dim_neighbourhood n ON n.neighbourhood_id = t.neighbourhood_id
        WHERE n.name = ? AND t.poi_id = ? LIMIT 1""", [from_neighbourhood, to_poi_id])
    if not rows:
        return {"error": "NO_ROUTE"}
    return {"minutes": int(rows[0][0]), "method": rows[0][1]}


def get_weather(city: str, start: str, end: str) -> dict:
    city = _city(city)
    if city is None:
        return {"error": "API_ERROR"}
    try:
        d0, d1 = date.fromisoformat(start), date.fromisoformat(end)
    except ValueError:
        return {"error": "API_ERROR"}
    if d1 < d0 or (d1 - d0).days + 1 > MAX_WEATHER_DAYS:
        return {"error": "API_ERROR"}
    rows = _query("""
        SELECT w.date, w.tmin, w.tmax, w.rain_prob, w.wind, w.kind
        FROM fact_weather w JOIN dim_city c USING (city_id) WHERE c.city_name = ?""", [city])
    table = {(r[0], r[5]): r for r in rows}
    days, d = [], d0
    while d <= d1:
        normal_day = date(2026, d.month, 28 if (d.month, d.day) == (2, 29) else d.day)
        row = table.get((d, "forecast")) or table.get((normal_day, "normal"))
        if row is None:
            return {"error": "API_ERROR"}
        days.append({"date": d.isoformat(), "tmin": row[1], "tmax": row[2],
                     "rain_prob": row[3], "wind": row[4], "kind": row[5]})
        d += timedelta(days=1)
    return {"days": days}



def tourist_tax(city: str, travel_date: str | None = None):
    """Taxe applicable par personne et par nuit.

    travel_date : date du voyage au format YYYY-MM-DD.
    Si aucune date n'est fournie, utilise la date actuelle.
    Retourne None si aucun tarif applicable n'est disponible.
    """

    city = _city(city)

    if city is None:
        return None

    try:
        target_date = (
            date.fromisoformat(travel_date)
            if travel_date is not None
            else date.today()
        )

    except (ValueError, TypeError):
        return None

    rows = _query("""
        SELECT t.tax_per_night_eur
        FROM fact_tourist_tax t
        JOIN dim_city c USING (city_id)

        WHERE c.city_name = ?
          AND t.valid_from <= ?
          AND (
              t.valid_to IS NULL
              OR t.valid_to >= ?
          )

        ORDER BY t.valid_from DESC,
                 t.price_date DESC

        LIMIT 1
    """, [city, target_date, target_date])

    return float(rows[0][0]) if rows else None


def search_activities(city: str, preferences: list, n: int) -> dict:
    """Version minimale : lieux avec un tarif officiel releve. Les preferences et la
    justification viendront du RAG ; lat/lon = centre ville en attendant la table des lieux."""
    city = _city(city)
    if city is None:
        return {"error": "NO_RESULT"}
    rows = _query(f"""
        SELECT a.name, a.price_eur, a.source_id, a.url, a.price_date, a.indoor,
               c.center_lat, c.center_lon
        FROM fact_activity_price a JOIN dim_city c USING (city_id)
        WHERE c.city_name = ? AND a.price_eur IS NOT NULL
        ORDER BY a.price_eur DESC LIMIT {int(n)}""", [city])
    options = [{"name": r[0], "justification": f"Tarif officiel releve le {r[4]} : {r[3]}",
                "source_id": r[2], "price_eur": r[1], "price_source_id": r[2],
                "lat": r[6], "lon": r[7], "indoor": bool(r[5])} for r in rows]
    return {"options": options} if options else {"error": "NO_RESULT"}
