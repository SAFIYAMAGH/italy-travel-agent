import duckdb

from agent import loop, run_logger


def _fetch(db, run_id):
    con = duckdb.connect(str(db), read_only=True)
    try:
        run = con.execute("SELECT status, n_iterations, saving, final_cost FROM fact_agent_run WHERE run_id = ?",
                          [run_id]).fetchone()
        n_it = con.execute("SELECT COUNT(*) FROM fact_agent_iteration WHERE run_id = ?", [run_id]).fetchone()[0]
    finally:
        con.close()
    return run, n_it


def test_journalisation_d_une_execution(tmp_path):
    db = tmp_path / "test.duckdb"
    state = loop.run({"city": "Florence", "days": 5, "budget_eur": 800})
    run, n_it = _fetch(db, run_logger.log_run(state, 0.1, "sim", db=db))
    assert run[0] == "success" and run[1] == n_it == len(state.history) and run[2] >= 0


def test_journalisation_sans_iteration(tmp_path):
    db = tmp_path / "test.duckdb"
    state = loop.run({"city": "Florence", "days": 5})          # budget manquant : needs_info
    run, n_it = _fetch(db, run_logger.log_run(state, 0.0, "sim", db=db))
    assert run[0] == "needs_info" and run[1] == 0 and n_it == 0 and run[3] is None
