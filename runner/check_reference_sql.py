"""
NL-to-SQL Transactions - Reference SQL Check
Executes the reference SQL of every request in scenarios/<family>/requests.json against
its own state-effect contract. Every reference must be ACCEPTED; a rejection means that either the
reference or the contract is wrong (oracle false reject).
"""

import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(CODE_DIR))

from runner.executor import DatabaseExecutor
from runner.scenario_requests import load_requests, scenario_dir
from runner.verifier import ScenarioVerifier


def run_check(families=None) -> int:
    """families: optional list of family names (command-line arguments); default: all families."""
    executor = DatabaseExecutor()
    failures = 0
    total = 0
    for scenario, requests in load_requests().items():
        if families and scenario not in families:
            continue
        s_dir = scenario_dir(scenario)
        conn = executor.get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
                cur.execute((s_dir / "schema.sql").read_text(encoding="utf-8"))
                cur.execute((s_dir / "invariants.sql").read_text(encoding="utf-8"))
            conn.commit()
        finally:
            conn.close()
        verifier = ScenarioVerifier(str(s_dir))

        for req in requests:
            total += 1
            res = executor.execute_single_candidate(
                verifier, req["reference_sql"], isolation_level="Read Committed",
                contract_override=req["contract_override"],
            )
            v = res["verdict"]
            ok = v["verdict"] == "ACCEPT"
            failures += 0 if ok else 1
            print(f"  [{'PASS' if ok else 'FAIL'}] {req['req_id']:<7} {req['category']:<10} "
                  f"{v['verdict']:<7} {v.get('detection_layer')}")
            if not ok:
                print(f"         reason: {v.get('reason')}")
                if res.get("runtime_error"):
                    print(f"         error : {res['runtime_error'].splitlines()[0]}")
                for msg in (v.get("violations") or [])[:3]:
                    print(f"         - {msg}")

    print(f"\nReference SQL accepted: {total - failures}/{total}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(run_check(sys.argv[1:]))
