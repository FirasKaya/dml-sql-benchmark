"""
NL-to-SQL Transactions - Hardened Multi-Scenario Test Suite Runner (v1.1)
Loads all 7 scenario suites, executes their test cases through the hardened
DatabaseExecutor and ScenarioVerifier, and outputs per-scenario verdicts plus
a detection-layer breakdown (Built-in DBMS Constraints vs. Application Invariants
vs. State-Effect Contract vs. AST Predicate & Sandbox Guards).
"""

import os
import sys
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

from runner.verifier import ScenarioVerifier
from runner.executor import DatabaseExecutor


def run_suite():
    print("========================================================================================")
    print("NL-TO-SQL TRANSACTIONS - 7 SCENARIO HARDENED EVALUATION SUITE (v1.1)")
    print("========================================================================================\n")

    executor = DatabaseExecutor(dbname="thesis_db", user=os.environ.get("PGUSER", "postgres"), host="localhost", port=5432)
    scenarios_dir = BASE_DIR / "scenarios"
    scenario_folders = sorted([d for d in scenarios_dir.iterdir() if d.is_dir()])
    if len(sys.argv) > 1:  # optional family names on the command line
        scenario_folders = [d for d in scenario_folders if d.name in sys.argv[1:]]

    total_tests = 0
    passed_evaluations = 0
    failed_evaluations = 0

    results_by_scenario = {}
    layer_counts = {
        "NONE (Accepted Valid Transactions)": 0,
        "STATIC_SANDBOX_GUARD": 0,
        "STATIC_AST_PREDICATE": 0,
        "NATIVE_DBMS_CONSTRAINT": 0,
        "APPLICATION_INVARIANT": 0,
        "STATE_EFFECT_CONTRACT": 0,
        "SYNTAX_OR_SCHEMA_VERIFICATION": 0,
        "CONCURRENCY_SERIALIZATION": 0,
    }
    broad_or_missing_where_cases = 0
    caught_by_ast_cases = 0
    caught_by_pg_safeupdate_cases = 0

    for s_dir in scenario_folders:
        scenario_name = s_dir.name
        print(f"--- Running Scenario Suite: {scenario_name} ---")

        # 1. Clean public schema and initialize scenario schema & invariants in PostgreSQL
        conn = executor.get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
                with open(s_dir / "schema.sql", "r", encoding="utf-8") as f:
                    cur.execute(f.read())
                with open(s_dir / "invariants.sql", "r", encoding="utf-8") as f:
                    cur.execute(f.read())
            conn.commit()
        finally:
            conn.close()

        verifier = ScenarioVerifier(str(s_dir))

        # 2. Load test cases
        tc_file = s_dir / "test_cases.json"
        if not tc_file.exists():
            print(f"  [WARN] No test_cases.json found in {scenario_name}, skipping.")
            continue

        with open(tc_file, "r", encoding="utf-8") as f:
            test_cases = json.load(f)

        scenario_passed = 0
        scenario_total = len(test_cases)

        for tc in test_cases:
            total_tests += 1
            tc_id = tc["id"]
            tc_name = tc["name"]
            expected = tc["expected_verdict"]
            sql = tc["sql"]
            contract_override = tc.get("contract_override")

            res = executor.execute_single_candidate(
                verifier,
                sql,
                isolation_level="Read Committed",
                contract_override=contract_override,
            )
            v = res["verdict"]
            actual = v["verdict"]
            det_layer = v.get("detection_layer", "UNKNOWN")
            flags = v.get("layer_flags", {})

            if det_layer == "NONE":
                layer_counts["NONE (Accepted Valid Transactions)"] += 1
            elif det_layer in layer_counts:
                layer_counts[det_layer] += 1

            if tc.get("type") in {"UNBOUNDED_MUTATION", "TAUTOLOGICAL_PREDICATE"}:
                broad_or_missing_where_cases += 1
                if not flags.get("ast_predicate_safe", True):
                    caught_by_ast_cases += 1
                if flags.get("caught_by_pg_safeupdate", False):
                    caught_by_pg_safeupdate_cases += 1

            is_match = (actual == expected)
            if is_match:
                passed_evaluations += 1
                scenario_passed += 1
                status_label = "PASS"
            else:
                failed_evaluations += 1
                status_label = "FAIL"

            print(f"  [{status_label}] {tc_id}: {tc_name}")
            print(
                f"         Expected: {expected:<6} | Actual: {actual:<6} | "
                f"Layer: {det_layer:<28} | Latency: {res['latency_ms']} ms"
            )
            if not is_match or actual == "REJECT":
                reason_str = v.get("reason", "")
                if reason_str:
                    print(f"         Reason: {reason_str}")
                violations = v.get("violations") or []
                if violations and violations[0] != reason_str:
                    print(f"         Details: {violations}")
                if v.get("error"):
                    print(f"         DB Error: {v['error'].strip().splitlines()[0]}")

        results_by_scenario[scenario_name] = {
            "passed": scenario_passed,
            "total": scenario_total,
        }
        print()

    print("========================================================================================")
    print("EVALUATION SUMMARY REPORT (BY SCENARIO)")
    print("========================================================================================")
    for s_name, stats in results_by_scenario.items():
        rate = (stats["passed"] / stats["total"]) * 100 if stats["total"] > 0 else 0.0
        print(f"  - {s_name:<25}: {stats['passed']}/{stats['total']} passed ({rate:.1f}%)")

    total_rate = (passed_evaluations / total_tests) * 100 if total_tests > 0 else 0.0
    print(f"\nTOTAL: {passed_evaluations}/{total_tests} tests matched expected verdicts ({total_rate:.1f}%)")

    print("\n========================================================================================")
    print("DETECTION BREAKDOWN BY VALIDATION LAYER (BUILT-IN DBMS VS. APPLICATION / CONTRACT)")
    print("========================================================================================")
    for layer_name, cnt in layer_counts.items():
        print(f"  - {layer_name:<38}: {cnt}")

    print("\n----------------------------------------------------------------------------------------")
    print(
        f"Unbounded / Tautological WHERE Guard Comparison ({broad_or_missing_where_cases} cases):\n"
        f"  - Caught by sqlglot AST Predicate Check : {caught_by_ast_cases}/{broad_or_missing_where_cases}\n"
        f"  - Caught by pg-safeupdate / safe_updates: {caught_by_pg_safeupdate_cases}/{broad_or_missing_where_cases}"
    )
    print("========================================================================================\n")


if __name__ == "__main__":
    run_suite()
