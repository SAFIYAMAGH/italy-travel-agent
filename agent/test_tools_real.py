import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import tools_real as t

CONTRACT = json.loads((Path(__file__).parent.parent / "docs" / "contract.json").read_text(encoding="utf-8-sig"))["tools"]
pytestmark = pytest.mark.skipif(not t.DB.exists(), reason="entrepot absent")


def test_vols_conformes_au_contrat():
    r = t.search_flights("TUN", "Florence", 12, 14, 300)
    assert set(r["options"][0]) == set(CONTRACT["search_flights"]["output"]["options"][0])
    assert all(o["is_simulated"] is True and o["source_id"] == "sim_flight_v1" for o in r["options"])


def test_hotels_conformes_au_contrat_et_reels():
    r = t.search_hotels("Florence", 4, 200)
    assert set(r["options"][0]) == set(CONTRACT["search_hotels"]["output"]["options"][0])
    assert all(o["is_simulated"] is False and o["source_id"] == "inside_airbnb" for o in r["options"])


def test_filtre_prix_max_des_hotels_reels():
    r = t.search_hotels("Rome", 3, 120)
    assert all(o["price_per_night"] <= 120 for o in r["options"])


def test_ville_invalide_et_aucun_resultat():
    assert t.search_hotels("Naples", 4, 200)["error"] in CONTRACT["search_hotels"]["errors"]
    assert t.search_flights("TUN", "Naples", 12, 14, 300)["error"] in CONTRACT["search_flights"]["errors"]
    assert t.search_hotels("Florence", 4, 1)["error"] == "NO_RESULT"


def test_meteo_previsions_ou_normales():
    r = t.get_weather("Rome", "2027-03-10", "2027-03-12")
    assert len(r["days"]) == 3
    assert all(d["kind"] in ("forecast", "normal") for d in r["days"])
    assert t.get_weather("Rome", "2027-03-12", "2027-03-10")["error"] in CONTRACT["get_weather"]["errors"]


def test_distance_connue_et_inconnue():
    row = t._query("""SELECT n.name, f.poi_id FROM fact_transit_time f
                      JOIN dim_neighbourhood n ON n.neighbourhood_id = f.neighbourhood_id LIMIT 1""")[0]
    assert t.get_distance(row[0], row[1])["minutes"] > 0
    assert t.get_distance("Quartier inconnu", "rome_colosseo")["error"] in CONTRACT["get_distance"]["errors"]
