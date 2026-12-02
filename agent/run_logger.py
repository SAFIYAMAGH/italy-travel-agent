"""Journalisation des executions de l'agent dans l'entrepot (SM-14) : alimente la BI de l'agent."""
import uuid
from datetime import datetime
from pathlib import Path

import duckdb

DB = Path(__file__).resolve().parent.parent / "data" / "warehouse.duckdb"

SCHEMA = """
CREATE TABLE IF NOT EXISTS fact_agent_run (
    run_id VARCHAR, logged_at TIMESTAMP, city VARCHAR, days INTEGER, budget_eur DOUBLE,
    tools_mode VARCHAR, status VARCHAR, message VARCHAR, n_iterations INTEGER,
    initial_cost DOUBLE, final_cost DOUBLE, saving DOUBLE, duration_s DOUBLE,
    tokens_in INTEGER, tokens_out INTEGER);
CREATE TABLE IF NOT EXISTS fact_agent_iteration (
    run_id VARCHAR, iteration INTEGER, lever VARCHAR, total_cost DOUBLE, gap DOUBLE,
    hotel VARCHAR, flight_eur DOUBLE, n_activities INTEGER);
"""


def log_run(state, duration_s, tools_mode, db=DB):
    """Ecrit une ligne dans fact_agent_run et une par iteration dans fact_agent_iteration."""
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    hist, req = state.history, state.request
    initial = hist[0]["total"] if hist else None
    final = hist[-1]["total"] if hist else None
    saving = round(initial - final, 2) if hist else None
    con = duckdb.connect(str(db))
    try:
        con.execute(SCHEMA)
        con.execute("INSERT INTO fact_agent_run VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    [run_id, datetime.now(), req.get("city"), req.get("days"), req.get("budget_eur"),
                     tools_mode, state.status, state.message, len(hist), initial, final, saving,
                     round(duration_s, 3), None, None])
        for h in hist:
            con.execute("INSERT INTO fact_agent_iteration VALUES (?,?,?,?,?,?,?,?)",
                        [run_id, h["n"], h["lever"], h["total"], h["gap"], h["hotel"],
                         h["flight"], h["n_activities"]])
    finally:
        con.close()
    return run_id
