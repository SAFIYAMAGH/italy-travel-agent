"""Outils SIMULES de l'agent (carte SM-04).

Toutes les valeurs ci-dessous sont des valeurs de TEST, pas de vraies donnees.
Au sprint 3 (SM-12), ces fonctions seront remplacees par les vrais outils
(search_hotels, search_flights, compute_budget...) en respectant le contrat
d'interface (EK-03). Chaque reponse porte is_simulated = True.
"""

NOTE = "valeurs de test, a remplacer par les vraies donnees"

_FLIGHTS = {
    "florence": [
        {"id": "F1", "label": "vol pratique (horaires confortables)", "price_eur": 210.0},
        {"id": "F2", "label": "vol avec escale", "price_eur": 165.0},
        {"id": "F3", "label": "vol avec escale, reservation anticipee", "price_eur": 140.0},
    ],
}

_HOTELS = {
    "florence": [
        {"id": "H1", "name": "Loft pres du Duomo", "price_per_night": 190.0, "rating": 4.8, "dist_center_km": 0.6},
        {"id": "H2", "name": "Studio Santa Croce", "price_per_night": 125.0, "rating": 4.6, "dist_center_km": 1.2},
        {"id": "H3", "name": "Chambre Oltrarno", "price_per_night": 78.0, "rating": 4.5, "dist_center_km": 1.8},
        {"id": "H4", "name": "Chambre Campo di Marte", "price_per_night": 52.0, "rating": 4.3, "dist_center_km": 3.5},
        {"id": "H5", "name": "Chambre Rifredi", "price_per_night": 40.0, "rating": 4.1, "dist_center_km": 4.8},
    ],
}

_ACTIVITIES = {
    "florence": [
        {"id": "A1", "name": "Musee des Offices (test)", "price_eur": 25.0, "indoor": True},
        {"id": "A2", "name": "Galerie de l'Academie (test)", "price_eur": 16.0, "indoor": True},
        {"id": "A3", "name": "Ensemble du Duomo (test)", "price_eur": 30.0, "indoor": False},
        {"id": "A4", "name": "Jardin de Boboli (test)", "price_eur": 10.0, "indoor": False},
        {"id": "A5", "name": "Piazzale Michelangelo", "price_eur": 0.0, "indoor": False},
        {"id": "A6", "name": "Palazzo Vecchio (test)", "price_eur": 14.0, "indoor": True},
        {"id": "A7", "name": "Basilique Santa Croce (test)", "price_eur": 8.0, "indoor": True},
    ],
}

_TAX_PER_NIGHT = {"florence": 4.0}


def _lookup(table: dict, city: str, key: str) -> dict:
    if city not in table:
        return {"ok": False, "error": f"ville inconnue dans les outils simules : {city}",
                "is_simulated": True}
    return {"ok": True, key: [dict(x) for x in table[city]], "is_simulated": True, "note": NOTE}


def search_flights(city: str) -> dict:
    return _lookup(_FLIGHTS, city, "flights")


def search_hotels(city: str) -> dict:
    return _lookup(_HOTELS, city, "hotels")


def search_activities(city: str) -> dict:
    return _lookup(_ACTIVITIES, city, "activities")


def compute_budget(flight_eur: float, hotel_per_night: float, nights: int,
                   activity_prices: list, city: str) -> dict:
    tax = _TAX_PER_NIGHT.get(city, 0.0) * nights
    parts = {
        "flight": round(flight_eur, 2),
        "hotel": round(hotel_per_night * nights, 2),
        "activities": round(sum(activity_prices), 2),
        "tax": round(tax, 2),
    }
    return {"ok": True, "parts": parts, "total": round(sum(parts.values()), 2),
            "is_simulated": True}
