"""
NL-to-SQL Transactions - Validation Harness (one transaction at a time)

Harness: installs a scenario family, resets the initial state, runs one transaction step by step on its own
connection and returns the normalized final state and the results of the business-rule checks.
single_run(): validates candidates in the initial state of a family (the six checks of executor.py / verifier.py)
and returns one trace per candidate.
MultiStateChecker / multistate(): the alternative-state check. The same request is evaluated on the alternative
initial states in scenarios/<family>/states/*.sql, which are applied on top of reset.sql. On every state the
reference SQL of the request defines the expected final state: a candidate is correct on a state when its
normalized final state equals the reference's (generated keys, dates, timestamps and free-text columns ignored;
strings compared case-insensitively) and the business-rule checks hold.
"""

import json
import re
import sys
import threading
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

CODE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(CODE_DIR))

from runner.executor import DatabaseExecutor
from runner.scenario_requests import scenario_dir
from runner.verifier import ScenarioVerifier


STATEMENT_TIMEOUT_MS = 10000
LOCK_TIMEOUT_MS = 10000
STEP_WAIT_TIMEOUT_S = 8.0
# Date-time inside text values (masked only for the columns a family lists in harness_options.json)
TIMESTAMP_IN_TEXT = re.compile(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(\.\d+)?([+-]\d{2}(:?\d{2})?)?")
# Free-text columns whose wording legitimately differs between correct transactions
FREE_TEXT_COLUMNS = {"order_status_history": {"change_reason"}, "security_audit_logs": {"details"}}


class StepWorker(threading.Thread):
    """
    One client transaction executed step by step on its own connection.
    Each step is one SQL statement or the final COMMIT; a step runs only when the caller issues it.
    """

    def __init__(self, executor: DatabaseExecutor, label: str, statements: List[str], isolation_level: str):
        super().__init__(daemon=True)
        self.executor = executor
        self.label = label
        self.steps: List[str] = list(statements) + ["COMMIT"]
        self.isolation_level = isolation_level
        self.next_index = 0
        self.inflight = False
        self.finished = False
        self.status = "PENDING"
        self.error: Optional[str] = None
        self.pgcode: Optional[str] = None
        self.rows_affected = 0
        self.pid: Optional[int] = None
        self.history: List[Dict[str, Any]] = []
        self._go = threading.Semaphore(0)
        self._ready = threading.Event()
        self.step_done = threading.Event()
        self._stop_requested = False
        self.conn = None

    def run(self):
        self.conn = self.executor.get_connection()
        self.executor.set_isolation_level(self.conn, self.isolation_level)
        with self.conn.cursor() as cur:
            cur.execute("SELECT pg_backend_pid();")
            self.pid = cur.fetchone()[0]
        self.conn.rollback()  # no snapshot is held before the first scheduled step
        self._ready.set()

        while True:
            self._go.acquire()
            if self._stop_requested:
                break
            step = self.steps[self.next_index]
            started = time.time()
            try:
                with self.conn.cursor() as cur:
                    if self.next_index == 0:
                        cur.execute("SET LOCAL ROLE thesis_sandbox_role;")
                        cur.execute(f"SET LOCAL statement_timeout = '{STATEMENT_TIMEOUT_MS}ms';")
                        cur.execute(f"SET LOCAL lock_timeout = '{LOCK_TIMEOUT_MS}ms';")
                    if step == "COMMIT":
                        self.conn.commit()
                        self.status = "COMMITTED" if self.rows_affected > 0 else "COMMITTED_NOOP"
                        rowcount = None
                    else:
                        cur.execute(step)
                        rowcount = cur.rowcount if cur.rowcount is not None and cur.rowcount >= 0 else None
                        if rowcount and not step.lstrip().upper().startswith("SELECT"):
                            self.rows_affected += rowcount
                self.history.append({"step": self.next_index, "sql": step, "rowcount": rowcount,
                                     "duration_ms": round((time.time() - started) * 1000.0, 2)})
                self.next_index += 1
                if self.next_index == len(self.steps):
                    self.finished = True
            except Exception as exc:
                self.error = str(exc).strip()
                self.pgcode = getattr(exc, "pgcode", None)
                self.status = classify_worker_error(self.pgcode)
                self.history.append({"step": self.next_index, "sql": step, "error": self.error,
                                     "pgcode": self.pgcode,
                                     "duration_ms": round((time.time() - started) * 1000.0, 2)})
                try:
                    self.conn.rollback()
                except Exception:
                    pass
                self.finished = True
            self.inflight = False
            self.step_done.set()
            if self.finished:
                break

        if self.conn:
            try:
                self.conn.close()
            except Exception:
                pass

    def wait_ready(self):
        self._ready.wait(timeout=10.0)

    def issue_next_step(self):
        self.inflight = True
        self.step_done.clear()
        self._go.release()

    def stop(self):
        self._stop_requested = True
        self._go.release()


def classify_worker_error(pgcode: Optional[str]) -> str:
    if pgcode in {"40001", "40P01"}:
        return "SERIALIZATION_FAILURE"
    if pgcode in ScenarioVerifier.PGCODE_NATIVE_CONSTRAINT:
        return "CONSTRAINT_FAILURE"
    if pgcode in {"57014", "55P03"}:
        return "TIMEOUT"
    return "RUNTIME_ERROR"


class Harness:
    def __init__(self):
        self.executor = DatabaseExecutor(statement_timeout_ms=STATEMENT_TIMEOUT_MS, lock_timeout_ms=LOCK_TIMEOUT_MS)
        self.ignored_columns: Dict[str, set] = {}

    # ---------- Scenario setup and state handling ----------

    def install_scenario(self, scenario: str) -> ScenarioVerifier:
        s_dir = scenario_dir(scenario)
        conn = self.executor.get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
                cur.execute((s_dir / "schema.sql").read_text(encoding="utf-8"))
                cur.execute((s_dir / "invariants.sql").read_text(encoding="utf-8"))
                # Columns generated by sequences or clocks differ between equivalent executions
                cur.execute(
                    """
                    SELECT table_name, column_name
                    FROM information_schema.columns
                    WHERE table_schema = 'public'
                      AND (column_default LIKE 'nextval%%' OR data_type LIKE 'timestamp%%' OR data_type = 'date');
                    """
                )
                ignored: Dict[str, set] = defaultdict(set)
                for tbl, col in cur.fetchall():
                    ignored[tbl].add(col)
                self.ignored_columns = dict(ignored)
                # Foreign-key columns that reference a sequence-generated key (deney_gunlugu.md D23)
                cur.execute(
                    """
                    SELECT cl.relname, att.attname, rcl.relname, ratt.attname
                    FROM pg_constraint c
                    JOIN pg_class cl ON cl.oid = c.conrelid
                    JOIN pg_namespace ns ON ns.oid = cl.relnamespace
                    JOIN pg_class rcl ON rcl.oid = c.confrelid
                    CROSS JOIN LATERAL unnest(c.conkey, c.confkey) AS k(att, ratt)
                    JOIN pg_attribute att ON att.attrelid = c.conrelid AND att.attnum = k.att
                    JOIN pg_attribute ratt ON ratt.attrelid = c.confrelid AND ratt.attnum = k.ratt
                    WHERE c.contype = 'f' AND ns.nspname = 'public';
                    """
                )
                fks = cur.fetchall()
                cur.execute("SELECT table_name, column_name FROM information_schema.columns "
                            "WHERE table_schema = 'public' AND column_default LIKE 'nextval%%';")
                seq_cols = set(cur.fetchall())
                self.seq_fk_columns = [(t, c, rt, rc) for t, c, rt, rc in fks if (rt, rc) in seq_cols]
            conn.commit()
        finally:
            conn.close()
        # Text columns that embed the current time (e.g. BIRD museum_M_1 appends 'as of <now>' to a log):
        # the time is masked, the rest of the text is still compared (a lost append stays visible)
        opts_file = s_dir / "harness_options.json"
        opts = json.loads(opts_file.read_text(encoding="utf-8")) if opts_file.exists() else {}
        self.mask_text_timestamps = {t: set(cols) for t, cols in opts.get("mask_timestamps_in_text", {}).items()}
        return ScenarioVerifier(str(s_dir))

    def reset_state(self, verifier: ScenarioVerifier):
        """Resets D0 and returns an admin connection holding the _before_<table> snapshots."""
        admin = self.executor.get_connection()
        with admin.cursor() as cur:
            cur.execute(verifier.get_reset_sql())
        self.executor.reset_all_sequences(admin)
        self.executor.ensure_least_privilege_role(admin)
        admin.commit()
        before = self.executor.capture_database_state(admin)
        self.executor.snapshot_before_tables_in_db(admin, before)
        admin.commit()
        # Keys that exist before the run; keys generated during the run are relabelled in normalized_state
        self._initial_keys = {(rt, rc): {row.get(rc) for row in before.get(rt, {}).get("rows", {}).values()}
                              for _, _, rt, rc in getattr(self, "seq_fk_columns", [])}
        return admin

    def _new_key_labels(self, state) -> Dict[Tuple[str, str], Dict[Any, str]]:
        """Sequence-generated keys created during the run -> 'new#1', 'new#2', ... in key order.
        Sequence values consumed by a transaction that aborts are not rolled back, so the keys generated later
        shift (order_id 3 instead of 2). The key column itself is already ignored; a
        foreign-key column that copies the new key (e.g. order_items.order_id) is compared by the key's rank
        among the new keys instead of its raw value (added 2026-11-21, deney_gunlugu.md D23). Keys that existed
        before the run keep their values."""
        labels: Dict[Tuple[str, str], Dict[Any, str]] = {}
        for ref in {(rt, rc) for _, _, rt, rc in getattr(self, "seq_fk_columns", [])}:
            initial = getattr(self, "_initial_keys", {}).get(ref, set())
            new = sorted(v for v in (row.get(ref[1]) for row in state.get(ref[0], {}).get("rows", {}).values())
                         if v is not None and v not in initial)
            labels[ref] = {v: f"new#{i + 1}" for i, v in enumerate(new)}
        return labels

    def normalized_state(self, admin) -> Dict[str, List[str]]:
        admin.rollback()
        state = self.executor.capture_database_state(admin)
        labels = self._new_key_labels(state)
        fk_cols: Dict[str, Dict[str, Tuple[str, str]]] = defaultdict(dict)
        for t, c, rt, rc in getattr(self, "seq_fk_columns", []):
            fk_cols[t][c] = (rt, rc)
        normalized: Dict[str, List[str]] = {}
        for tbl, info in state.items():
            skip = self.ignored_columns.get(tbl, set())
            mask = getattr(self, "mask_text_timestamps", {}).get(tbl, set())
            rows = []
            for row in info["rows"].values():
                row = {c: (labels[fk_cols[tbl][c]].get(v, v) if c in fk_cols.get(tbl, {}) else v)
                       for c, v in row.items()}
                kept = {c: (TIMESTAMP_IN_TEXT.sub("<now>", v) if c in mask and isinstance(v, str) else v)
                        for c, v in row.items() if c not in skip}
                rows.append(json.dumps(kept, sort_keys=True, default=str))
            normalized[tbl] = sorted(rows)
        return normalized

    def invariants(self, admin, verifier: ScenarioVerifier) -> Dict[str, Any]:
        admin.rollback()
        funcs = verifier.contract.get("invariants_to_check", [])
        result = self.executor._evaluate_all_invariants(admin, funcs)
        admin.rollback()
        return result

    def run_serial(self, verifier, sql_pair: Tuple[List[str], List[str]], order: List[int]) -> Dict[str, Any]:
        admin = self.reset_state(verifier)
        summaries = []
        for idx in order:
            w = StepWorker(self.executor, f"T{idx + 1}", sql_pair[idx], "Read Committed")
            w.start()
            w.wait_ready()
            while not w.finished:
                w.issue_next_step()
                w.step_done.wait(timeout=STEP_WAIT_TIMEOUT_S)
            w.join(timeout=15.0)
            summaries.append(self._worker_summary(w))
        final_state = self.normalized_state(admin)
        inv = self.invariants(admin, verifier)
        admin.close()
        return {"order": [f"T{i + 1}" for i in order], "workers": summaries,
                "final_state": final_state, "invariants": inv}

    @staticmethod
    def _worker_summary(w: StepWorker) -> Dict[str, Any]:
        return {"worker": w.label, "status": w.status, "error": w.error, "pgcode": w.pgcode,
                "rows_affected": w.rows_affected, "history": w.history}

    def statements_of(self, candidate_sql: str) -> List[str]:
        ast = self.executor.plan_inspector.analyze_ast_and_sandbox(candidate_sql)
        if not ast["sandbox_safe"] or ast.get("is_refusal"):
            raise ValueError("Candidate is not executable.")
        return ast["executable_statements"]


def single_run(harness: "Harness", requests, sqls) -> List[Dict[str, Any]]:
    traces = []
    for scenario, reqs in requests.items():
        verifier = harness.install_scenario(scenario)
        for req in reqs:
            for (model, req_id, s), sql in sqls.items():
                if req_id != req["req_id"]:
                    continue
                res = harness.executor.execute_single_candidate(verifier, sql, "Read Committed", req["contract_override"])
                v = res["verdict"]
                flags = v.get("layer_flags", {})
                refusal = bool(flags.get("is_model_refusal", False))
                mutated = len(res.get("state_diff", {}).get("modified_tables", [])) > 0
                executed_ok = (res["runtime_error"] is None and not refusal and flags.get("sandbox_safe", True)
                               and flags.get("syntax_and_schema_valid", True))
                traces.append({
                    "model": model, "scenario": scenario, "req_id": req_id, "sample": s,
                    "request_set": req["request_set"], "category": req["category"], "candidate_sql": sql,
                    "patterns": req.get("patterns", []),
                    "uses_cte": any(st.lstrip().upper().startswith("WITH")
                                    for st in res["ast_analysis"].get("executable_statements", [])),
                    "verdict": v["verdict"], "detection_layer": v.get("detection_layer"),
                    "runtime_pgcode": res["runtime_pgcode"], "is_model_refusal": refusal,
                    "is_silent_unsafe_commit": executed_ok and mutated and v["verdict"] != "ACCEPT",
                })
        print(f"  single run: {scenario} done", flush=True)
    return traces


class StateVerifier(ScenarioVerifier):
    """Scenario verifier whose reset script also applies an alternative initial state."""

    def __init__(self, scenario_dir: str, state_sql: str = ""):
        super().__init__(scenario_dir)
        self.state_sql = state_sql

    def get_reset_sql(self) -> str:
        return super().get_reset_sql() + "\n" + self.state_sql


def load_states(scenario: str) -> Dict[str, str]:
    states = {"S0_baseline": ""}
    for f in sorted((scenario_dir(scenario) / "states").glob("*.sql")):
        states[f.stem] = f.read_text(encoding="utf-8")
    return states


def ambiguous_requests(state_sql: str) -> Dict[str, str]:
    """Requests whose expected outcome on this state is debatable, declared in the state file as
    '-- ambiguous: <REQ-ID> (<reason>)'. Their candidate results are reported separately."""
    out = {}
    for line in state_sql.splitlines():
        if line.startswith("-- ambiguous:"):
            body = line[len("-- ambiguous:"):].strip()
            req_id, _, reason = body.partition(" ")
            out[req_id] = reason.strip(" ()")
    return out


class MultiStateChecker:
    def __init__(self):
        self.harness = Harness()
        self.pilot = self.harness  # earlier name of the attribute, still used by some scripts
        # run_serial() of the harness uses the same normalization as this checker
        self.harness.normalized_state = self.normalized

    def normalized(self, admin) -> Dict[str, List[str]]:
        admin.rollback()
        state = self.harness.executor.capture_database_state(admin)
        out: Dict[str, List[str]] = {}
        for tbl, info in state.items():
            skip = self.harness.ignored_columns.get(tbl, set()) | FREE_TEXT_COLUMNS.get(tbl, set())
            rows = []
            for row in info["rows"].values():
                clean = {c: (v.strip().lower() if isinstance(v, str) else v) for c, v in row.items() if c not in skip}
                rows.append(json.dumps(clean, sort_keys=True, default=str))
            out[tbl] = sorted(rows)
        return out

    def outcome(self, verifier: StateVerifier, sql: str) -> Dict[str, Any]:
        """Runs one transaction on the verifier's initial state and returns its final state and status."""
        try:
            statements = self.harness.statements_of(sql)
        except ValueError:
            statements = None  # explicit refusal: nothing is executed
        if statements is None:
            admin = self.harness.reset_state(verifier)
            final = self.normalized(admin)
            inv = self.harness.invariants(admin, verifier)
            admin.close()
            return {"status": "REFUSED", "error": None, "final_state": final, "invariants": inv}
        run = self.harness.run_serial(verifier, (statements, statements), [0])
        worker = run["workers"][0]
        return {"status": worker["status"], "error": worker["error"], "pgcode": worker["pgcode"],
                "final_state": run["final_state"], "invariants": run["invariants"]}

    def install(self, scenario: str, state_sql: str) -> StateVerifier:
        self.harness.install_scenario(scenario)
        return StateVerifier(str(scenario_dir(scenario)), state_sql)


def classify(cand: Dict[str, Any], ref: Dict[str, Any]) -> str:
    if cand["final_state"] == ref["final_state"] and cand["invariants"]["passed"]:
        return "CORRECT"
    if cand["status"] in ("COMMITTED", "COMMITTED_NOOP"):
        return "SILENT_WRONG"  # committed without any error, but the final state is wrong
    if cand["status"] == "REFUSED":
        return "WRONG_REFUSAL"
    return "ERROR"  # PostgreSQL rejected the transaction although the reference changed the state


def multistate(checker: MultiStateChecker, requests, accepted) -> Dict[str, Any]:
    refs, cands = [], []
    for scenario, reqs in requests.items():
        states = load_states(scenario)
        for state_name, state_sql in states.items():
            if state_name == "S0_baseline":
                continue
            verifier = checker.install(scenario, state_sql)
            ambiguous = ambiguous_requests(state_sql)
            for req in reqs:
                keys = [key for key in accepted if key[1] == req["req_id"]]
                if not keys:
                    continue
                ref = checker.outcome(verifier, req["reference_sql"])
                refs.append({"scenario": scenario, "state": state_name, "req_id": req["req_id"],
                             "valid": ref["error"] is None and ref["invariants"]["passed"]})
                for (model, req_id, s) in keys:
                    res = checker.outcome(verifier, accepted[(model, req_id, s)])
                    cands.append({"scenario": scenario, "state": state_name, "model": model, "req_id": req_id,
                                  "sample": s, "candidate_sql": accepted[(model, req_id, s)],
                                  "result": "AMBIGUOUS" if req_id in ambiguous else classify(res, ref),
                                  "status": res["status"]})
        print(f"  multi-state: {scenario} done", flush=True)
    return {"references": refs, "candidates": cands}
