"""Lance la boucle sur les donnees REELLES de l'entrepot (SM-12) et journalise l'execution (SM-14).
Usage : python scripts/run_agent_real.py Florence 5 800"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent import loop, run_logger, tools_real  # noqa: E402

city = sys.argv[1] if len(sys.argv) > 1 else "Florence"
days = int(sys.argv[2]) if len(sys.argv) > 2 else 5
budget = float(sys.argv[3]) if len(sys.argv) > 3 else 800

t0 = time.time()
state = loop.run({"city": city, "days": days, "budget_eur": budget}, tools=tools_real)
duration = time.time() - t0
loop.report(state)

if state.plan:
    f, h = state.plan["flight"], state.plan["hotel"]
    print("Detail du plan final :")
    print(f"  Vol      : {f['price_eur']:.2f} EUR ({'SIMULE' if f['is_simulated'] else 'reel'}, source {f['source_id']})")
    print(f"  Hotel    : annonce {h['listing_id']}, {h['price_per_night']:.2f} EUR/nuit, {h['neighbourhood']}, "
          f"{h['dist_center_km']} km du centre (source {h['source_id']})")
    for a in state.plan["activities"]:
        print(f"  Activite : {a['name']}, {a['price_eur']:.2f} EUR (source {a['price_source_id']})")
    print("  Budget   :", state.costs["breakdown"])

run_id = run_logger.log_run(state, duration, "real")
print(f"Execution journalisee : {run_id} ({duration:.2f} s)")
