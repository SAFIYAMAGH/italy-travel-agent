"""Lance la boucle sur les donnees REELLES de l'entrepot (SM-12).
Usage : python scripts\\run_agent_real.py Florence 5 800"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent import loop, tools_real  # noqa: E402

city = sys.argv[1] if len(sys.argv) > 1 else "Florence"
days = int(sys.argv[2]) if len(sys.argv) > 2 else 5
budget = float(sys.argv[3]) if len(sys.argv) > 3 else 800
loop.report(loop.run({"city": city, "days": days, "budget_eur": budget}, tools=tools_real))
