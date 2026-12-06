"""Outils SIMULES de l'agent (carte SM-04), alignes sur docs/contract.json v1.1.

Toutes les valeurs sont des valeurs de TEST, pas de vraies donnees.
Au sprint 3 (SM-12), ces fonctions seront remplacees par les vrais outils
(search_hotels, search_flights, compute_budget...) avec les memes signatures.
Erreurs : {"error": "CODE"} avec un code de la liste "errors" du contrat.
"""

CITIES = ["Rome", "Florence", "Milan"]
SIM_TOURIST_TAX = {"Florence": 4.0}     # valeur de test ; la vraie vient de la table des tarifs

_CENTER = {"Florence": (43.7731, 11.2560)}

_FLIGHTS = {
    "Florence": [
        ("FL-001", 210.0),      # le plus pratique (premier de la liste)
        ("FL-002", 165.0),      # avec escale
        ("FL-003", 140.0),      # avec escale, reservation anticipee
    ],
}

# (listing_id, nom, quartier, prix/nuit, distance au centre en km)
_HOTELS = {
    "Florence": [
        (900001, "Loft pres du Duomo (test)", "Centro Storico", 190.0, 0.6),
        (900002, "Studio proche du centre (test)", "Centro Storico", 125.0, 1.2),
        (900003, "Chambre Campo di Marte (test)", "Campo di Marte", 78.0, 2.4),
        (900004, "Chambre Rifredi (test)", "Rifredi", 52.0, 3.5),
        (900005, "Chambre Isolotto (test)", "Isolotto Legnaia", 40.0, 4.8),
    ],
}

# (nom, prix, interieur)
_ACTIVITIES = {
    "Florence": [
        ("Musee des Offices (test)", 25.0, True),
        ("Galerie de l'Academie (test)", 16.0, True),
        ("Ensemble du Duomo (test)", 30.0, False),
        ("Jardin de Boboli (test)", 10.0, False),
        ("Piazzale Michelangelo", 0.0, False),
        ("Palazzo Vecchio (test)", 14.0, True),
        ("Basilique Santa Croce (test)", 8.0, True),
    ],
}


def _check_city(city: str, table: dict, invalid_code: str = "INVALID_CITY"):
    if city not in CITIES:
        return {"error": invalid_code}
    if city not in table:
        return {"error": "NO_RESULT"}      # ville valide mais pas encore simulee
    return None


def search_flights(origin: str, city: str, month: int, days_before_booking: int,
                   max_price: float) -> dict:
    err = _check_city(city, _FLIGHTS)
    if err:
        return err
    options = [{"flight_id": fid, "airport": "FLR", "price_eur": price,
                "travel_month": month, "days_before_booking": days_before_booking,
                "source_id": "sim_flight_v1", "is_simulated": True}
               for fid, price in _FLIGHTS[city] if price <= max_price]
    return {"options": options} if options else {"error": "NO_RESULT"}


def search_hotels(city: str, nights: int, max_price_per_night: float,
                  neighbourhood: str | None = None) -> dict:
    err = _check_city(city, _HOTELS)
    if err:
        return err
    lat0, lon0 = _CENTER[city]
    options = [{"listing_id": lid, "name": name, "neighbourhood": nb,
                "price_per_night": price, "lat": round(lat0 + dist / 111.0, 5), "lon": lon0,
                "dist_center_km": dist, "source_id": "sim_hotel_v1", "is_simulated": True}
               for lid, name, nb, price, dist in _HOTELS[city]
               if price <= max_price_per_night and neighbourhood in (None, nb)]
    return {"options": options} if options else {"error": "NO_RESULT"}


def search_activities(city: str, preferences: list, n: int) -> dict:
    err = _check_city(city, _ACTIVITIES, invalid_code="NO_RESULT")
    if err:
        return err
    lat0, lon0 = _CENTER[city]
    options = [{"name": name, "justification": "activité de test (aucune source réelle)",
                "source_id": "sim_activity_v1", "price_eur": price,
                "price_source_id": "sim_activity_v1", "lat": lat0, "lon": lon0,
                "indoor": indoor}
               for name, price, indoor in _ACTIVITIES[city]][:n]
    return {"options": options}


def compute_budget(flight: float, hotel_per_night: float, nights: int,
                   activities_total: float, tourist_tax_per_night: float, cap: float) -> dict:
    breakdown = {"flight": round(flight, 2),
                 "hotel": round(hotel_per_night * nights, 2),
                 "activities": round(activities_total, 2),
                 "tax": round(tourist_tax_per_night * nights, 2)}
    total = round(sum(breakdown.values()), 2)
    return {"total": total, "breakdown": breakdown,
            "within_budget": total <= cap, "gap": round(total - cap, 2)}


def tourist_tax(city: str, travel_date: str | None = None):
    """Taxe de sejour simulee pour les tests.

    travel_date assure la compatibilite avec tools_real.
    Les tarifs simules restent constants dans le temps.
    """
    return SIM_TOURIST_TAX.get(city, 0.0)