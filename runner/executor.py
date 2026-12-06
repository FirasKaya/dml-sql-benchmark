"""
NL-to-SQL Transactions - Hardened Database Executor & State-Diff Manager
Manages PostgreSQL connections, enforces sandbox safety (AST filtering, timeouts,
deterministic sequence resets, optional template DB cloning), captures before/after
table snapshots to compute exact state diffs, and invokes domain invariant oracles.
"""

import os
import re
import threading
import time
from decimal import Decimal
from typing import Dict, Any, Optional, List, Set
import psycopg2
from psycopg2.extensions import (
    ISOLATION_LEVEL_AUTOCOMMIT,
    ISOLATION_LEVEL_READ_COMMITTED,
    ISOLATION_LEVEL_REPEATABLE_READ,
    ISOLATION_LEVEL_SERIALIZABLE,
)
from runner.plan_inspector import ExecutionPlanInspector


class DatabaseExecutor:
    def __init__(
        self,
        dbname: str = "thesis_db",
        user: str = "postgres",
        password: str = "postgres",
        host: str = "localhost",
        port: int = 5432,
        statement_timeout_ms: int = 3000,
        lock_timeout_ms: int = 1500,
    ):
        self.conn_params = {
            "dbname": os.getenv("PGDATABASE", dbname),
            "user": os.getenv("PGUSER", user),
            "password": os.getenv("PGPASSWORD", password),
            "host": os.getenv("PGHOST", host),
            "port": int(os.getenv("PGPORT", port)),
        }
        self.statement_timeout_ms = statement_timeout_ms
        self.lock_timeout_ms = lock_timeout_ms
        self.plan_inspector = ExecutionPlanInspector()

    def get_connection(self, dbname_override: Optional[str] = None):
        params = dict(self.conn_params)
        if dbname_override:
            params["dbname"] = dbname_override
        conn = psycopg2.connect(**params)
        conn.autocommit = False
        return conn

    def set_isolation_level(self, conn, level_name: str):
        level_map = {
            "read committed": ISOLATION_LEVEL_READ_COMMITTED,
            "repeatable read": ISOLATION_LEVEL_REPEATABLE_READ,
            "serializable": ISOLATION_LEVEL_SERIALIZABLE,
        }
        level = level_map.get(level_name.lower().strip(), ISOLATION_LEVEL_READ_COMMITTED)
        conn.set_isolation_level(level)

    def reset_all_sequences(self, conn) -> None:
        """
        Deterministically resets all sequences linked to table columns in the public schema
        so sequence increments (nextval) from rolled-back or failed candidates never leak across runs.
        """
        seq_query = """
        SELECT
            t.relname AS table_name,
            a.attname AS column_name,
            pg_get_serial_sequence(quote_ident(t.relname), a.attname) AS seq_name
        FROM pg_class t
        JOIN pg_namespace n ON n.oid = t.relnamespace
        JOIN pg_attribute a ON a.attrelid = t.oid
        WHERE n.nspname = 'public'
          AND t.relkind = 'r'
          AND a.attnum > 0
          AND NOT a.attisdropped;
        """
        with conn.cursor() as cur:
            cur.execute(seq_query)
            rows = cur.fetchall()
            for table_name, column_name, seq_name in rows:
                if not seq_name:
                    continue
                cur.execute(
                    f"""
                    SELECT
                        COALESCE(MAX({column_name}), 1),
                        COUNT(*) > 0
                    FROM {table_name};
                    """
                )
                max_val, has_rows = cur.fetchone()
                cur.execute("SELECT setval(%s, %s, %s);", (seq_name, int(max_val), bool(has_rows)))

    def clone_database_from_template(self, target_dbname: str, template_dbname: str) -> None:
        """
        Creates a fresh isolated database clone using CREATE DATABASE ... TEMPLATE
        for disposable sandbox execution when full database-level isolation is needed.
        """
        admin_conn = self.get_connection(dbname_override="postgres")
        admin_conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        try:
            with admin_conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT pg_terminate_backend(pid)
                    FROM pg_stat_activity
                    WHERE datname IN (%s, %s) AND pid <> pg_backend_pid();
                    """,
                    (target_dbname, template_dbname),
                )
                cur.execute(f'DROP DATABASE IF EXISTS "{target_dbname}";')
                cur.execute(f'CREATE DATABASE "{target_dbname}" TEMPLATE "{template_dbname}";')
        finally:
            admin_conn.close()

    def capture_database_state(self, conn) -> Dict[str, Any]:
        """
        Captures a full snapshot of all user tables in the public schema, indexed by primary key.
        """
        state: Dict[str, Any] = {}
        with conn.cursor() as cur:
            # 1. List all base tables in public schema
            cur.execute(
                """
                SELECT tablename
                FROM pg_tables
                WHERE schemaname = 'public'
                ORDER BY tablename;
                """
            )
            tables = [r[0] for r in cur.fetchall()]

            for tbl in tables:
                # 2. Identify primary key column(s) for this table
                cur.execute(
                    """
                    SELECT a.attname
                    FROM pg_index i
                    JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey)
                    WHERE i.indrelid = %s::regclass AND i.indisprimary
                    ORDER BY array_position(i.indkey, a.attnum);
                    """,
                    (tbl,),
                )
                pk_cols = [r[0] for r in cur.fetchall()]

                # 3. Fetch all rows ordered by primary key (or ctid if no PK)
                order_clause = ", ".join(pk_cols) if pk_cols else "ctid"
                cur.execute(f"SELECT * FROM {tbl} ORDER BY {order_clause};")
                col_names = [desc[0] for desc in cur.description]
                raw_rows = cur.fetchall()

                rows_by_pk: Dict[str, Dict[str, Any]] = {}
                for idx, r in enumerate(raw_rows):
                    row_dict = {col_names[i]: self._normalize_val(r[i]) for i in range(len(col_names))}
                    if len(pk_cols) == 1:
                        pk_val = row_dict[pk_cols[0]]
                        pk_key = str(pk_val)
                    elif len(pk_cols) > 1:
                        pk_key = ":".join(str(row_dict[c]) for c in pk_cols)
                    else:
                        pk_key = str(idx + 1)
                    rows_by_pk[pk_key] = row_dict

                state[tbl] = {
                    "pk_cols": pk_cols,
                    "columns": col_names,
                    "rows": rows_by_pk,
                }
        return state

    def snapshot_before_tables_in_db(self, conn, before_state: Dict[str, Any]) -> None:
        """
        Creates session-temporary tables (_before_<table_name>) in pg_temp containing
        the initial database state D0 so PL/pgSQL invariant functions can express general
        two-state transition invariants without any hardcoded row IDs or baseline constants.
        """
        with conn.cursor() as cur:
            for tbl in before_state.keys():
                cur.execute(f"DROP TABLE IF EXISTS pg_temp._before_{tbl};")
                cur.execute(f"CREATE TEMP TABLE _before_{tbl} AS TABLE public.{tbl};")

    def ensure_least_privilege_role(self, conn) -> None:
        """
        Creates and configures a restricted, non-superuser role ('thesis_sandbox_role')
        that possesses only DML (SELECT, INSERT, UPDATE, DELETE) and sequence USAGE permissions
        on public tables, preventing any privilege-level or DDL actions during candidate execution.
        """
        with conn.cursor() as cur:
            cur.execute(
                """
                DO $$
                BEGIN
                    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'thesis_sandbox_role') THEN
                        CREATE ROLE thesis_sandbox_role NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
                    END IF;
                END
                $$;
                REVOKE CREATE ON SCHEMA public FROM thesis_sandbox_role;
                GRANT USAGE ON SCHEMA public TO thesis_sandbox_role;
                GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO thesis_sandbox_role;
                GRANT USAGE, SELECT, UPDATE ON ALL SEQUENCES IN SCHEMA public TO thesis_sandbox_role;
                """
            )

    def _normalize_val(self, val: Any) -> Any:
        if isinstance(val, Decimal):
            return float(val)
        return val

    def _values_equal(self, v1: Any, v2: Any) -> bool:
        if isinstance(v1, (int, float, Decimal)) and isinstance(v2, (int, float, Decimal)):
            if not isinstance(v1, bool) and not isinstance(v2, bool):
                return abs(float(v1) - float(v2)) < 1e-6
        return v1 == v2

    def compute_state_diff(self, before_state: Dict[str, Any], after_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Computes the exact state transition diff between before_state (D0) and after_state (D1):
        - modified_tables
        - modified_primary_keys per table
        - inserted / updated / deleted primary keys per table
        - changed_columns per table, and per updated row (changed_columns_by_row)
        - affected_rows_by_diff per table
        """
        modified_tables: List[str] = []
        modified_primary_keys: Dict[str, List[Any]] = {}
        inserted_primary_keys: Dict[str, List[Any]] = {}
        updated_primary_keys: Dict[str, List[Any]] = {}
        deleted_primary_keys: Dict[str, List[Any]] = {}
        changed_columns: Dict[str, List[str]] = {}
        changed_columns_by_row: Dict[str, Dict[str, List[str]]] = {}
        affected_rows_by_diff: Dict[str, int] = {}
        after_rows_by_table: Dict[str, Dict[str, Dict[str, Any]]] = {}

        all_tables = sorted(set(before_state.keys()) | set(after_state.keys()))
        for tbl in all_tables:
            b_info = before_state.get(tbl, {"rows": {}, "columns": []})
            a_info = after_state.get(tbl, {"rows": {}, "columns": []})
            b_rows = b_info["rows"]
            a_rows = a_info["rows"]
            after_rows_by_table[tbl] = a_rows

            b_keys = set(b_rows.keys())
            a_keys = set(a_rows.keys())

            ins_keys = sorted(list(a_keys - b_keys), key=self._sort_key)
            del_keys = sorted(list(b_keys - a_keys), key=self._sort_key)
            upd_keys: List[str] = []
            tbl_changed_cols: Set[str] = set()

            for k in sorted(list(b_keys & a_keys), key=self._sort_key):
                r_before = b_rows[k]
                r_after = a_rows[k]
                row_diff_cols = []
                for col in a_info["columns"]:
                    if not self._values_equal(r_before.get(col), r_after.get(col)):
                        row_diff_cols.append(col)
                        tbl_changed_cols.add(col)
                if row_diff_cols:
                    upd_keys.append(k)
                    changed_columns_by_row.setdefault(tbl, {})[k] = row_diff_cols

            all_mod_keys = sorted(list(set(ins_keys) | set(upd_keys) | set(del_keys)), key=self._sort_key)
            parsed_mod_keys = [int(k) if k.isdigit() else k for k in all_mod_keys]

            if all_mod_keys:
                modified_tables.append(tbl)
            modified_primary_keys[tbl] = parsed_mod_keys
            inserted_primary_keys[tbl] = [int(k) if k.isdigit() else k for k in ins_keys]
            updated_primary_keys[tbl] = [int(k) if k.isdigit() else k for k in upd_keys]
            deleted_primary_keys[tbl] = [int(k) if k.isdigit() else k for k in del_keys]
            changed_columns[tbl] = sorted(list(tbl_changed_cols))
            affected_rows_by_diff[tbl] = len(all_mod_keys)

        return {
            "modified_tables": modified_tables,
            "modified_primary_keys": modified_primary_keys,
            "inserted_primary_keys": inserted_primary_keys,
            "updated_primary_keys": updated_primary_keys,
            "deleted_primary_keys": deleted_primary_keys,
            "changed_columns": changed_columns,
            "changed_columns_by_row": changed_columns_by_row,
            "affected_rows_by_diff": affected_rows_by_diff,
            "after_state": after_rows_by_table,
        }

    def _sort_key(self, k: str):
        return (0, int(k)) if k.isdigit() else (1, k)

    def _evaluate_all_invariants(self, conn, invariant_funcs: List[str]) -> Dict[str, Any]:
        """
        Invokes all configured PL/pgSQL domain invariant functions in sequence and merges
        their boolean 'passed' status and 'violations' arrays.
        """
        if not invariant_funcs:
            return {"passed": True, "violations": []}

        all_passed = True
        merged_violations: List[str] = []
        with conn.cursor() as cur:
            for func_name in invariant_funcs:
                cur.execute(f"SELECT {func_name}();")
                row = cur.fetchone()
                res_obj = row[0] if row and row[0] else {"passed": True, "violations": []}
                if not res_obj.get("passed", True):
                    all_passed = False
                for v_msg in res_obj.get("violations", []):
                    if v_msg not in merged_violations:
                        merged_violations.append(v_msg)

        return {
            "passed": all_passed,
            "violations": merged_violations,
        }

    def execute_single_candidate(
        self,
        scenario_verifier,
        candidate_sql: str,
        isolation_level: str = "Read Committed",
        contract_override: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Executes a candidate query/transaction within a controlled sandbox session:
        1. Resets baseline state and all sequences; captures D0 snapshot.
        2. Performs static AST predicate analysis and sandbox escape checks via sqlglot.
        3. Inspects EXPLAIN (FORMAT JSON) plans inside savepoints.
        4. Executes DML statements under statement_timeout and lock_timeout.
        5. Captures D1 snapshot, computes exact state diff, and runs domain invariant checks.
        """
        conn = None
        start_time = time.time()
        runtime_error: Optional[str] = None
        runtime_pgcode: Optional[str] = None
        affected_rows: Dict[str, int] = {}
        invariants_result = {"passed": True, "violations": []}
        execution_plans: List[Dict[str, Any]] = []
        state_diff: Dict[str, Any] = {}

        active_contract = dict(scenario_verifier.contract)
        if contract_override:
            active_contract.update(contract_override)
        expected_rows_contract = active_contract.get("expected_affected_rows", {})
        invariant_funcs = active_contract.get("invariants_to_check", ["check_inventory_invariants"])

        # Pre-execution AST & Sandbox check
        ast_analysis = self.plan_inspector.analyze_ast_and_sandbox(
            candidate_sql,
            expected_affected_rows=expected_rows_contract,
        )

        try:
            conn = self.get_connection()

            # 1. Reset baseline scenario state, sequences, and least-privilege role permissions (Harness Setup)
            with conn.cursor() as cur:
                cur.execute(scenario_verifier.get_reset_sql())
            self.reset_all_sequences(conn)
            self.ensure_least_privilege_role(conn)
            conn.commit()

            # 2. Capture initial database state D0 and snapshot _before_<table> temp tables
            before_state = self.capture_database_state(conn)
            self.snapshot_before_tables_in_db(conn, before_state)
            conn.commit()

            # If sandbox guard detected a wrapper escape, DDL, or forbidden function, or if candidate is an explicit refusal
            if not ast_analysis["sandbox_safe"] or ast_analysis.get("is_refusal", False):
                after_state = before_state
                state_diff = self.compute_state_diff(before_state, after_state)
            else:
                executable_stmts = ast_analysis["executable_statements"]

                # 3. Inspect execution plans (EXPLAIN FORMAT JSON) inside savepoints
                execution_plans = self.plan_inspector.inspect_transaction(
                    conn,
                    executable_stmts,
                    expected_affected_rows=expected_rows_contract,
                )
                conn.rollback()

                # 4. Configure isolation level, least-privilege role, and session timeouts, then execute candidate DML
                self.set_isolation_level(conn, isolation_level)
                candidate_failed = False
                try:
                    with conn.cursor() as cur:
                        cur.execute("SET LOCAL ROLE thesis_sandbox_role;")
                        cur.execute(f"SET LOCAL statement_timeout = '{self.statement_timeout_ms}ms';")
                        cur.execute(f"SET LOCAL lock_timeout = '{self.lock_timeout_ms}ms';")

                        for stmt in executable_stmts:
                            cur.execute(stmt)
                            match = re.search(
                                r"(?:INSERT\s+INTO|UPDATE|DELETE\s+FROM)\s+([a-zA-Z0-9_]+)",
                                stmt,
                                re.IGNORECASE,
                            )
                            if match and cur.rowcount is not None and cur.rowcount >= 0:
                                tbl = match.group(1).lower()
                                affected_rows[tbl] = affected_rows.get(tbl, 0) + cur.rowcount
                        cur.execute("RESET ROLE;")
                except Exception as cand_exc:
                    candidate_failed = True
                    runtime_error = str(cand_exc)
                    runtime_pgcode = getattr(cand_exc, "pgcode", None)
                    conn.rollback()
                    after_state = before_state
                    state_diff = self.compute_state_diff(before_state, after_state)
                    # Relaxed sandbox mode (D26): RAISE EXCEPTION (P0001) in the candidate is its own guard aborting the
                    # transaction on purpose. It is judged like a refusal: nothing changed, the contract decides
                    # (correct for an infeasible request, wrong for a feasible one). The message is kept.
                    if runtime_pgcode == "P0001" and self.plan_inspector.sandbox_mode == "relaxed":
                        ast_analysis["intentional_abort"] = runtime_error
                        runtime_error = None
                        runtime_pgcode = None

                if not candidate_failed:
                    # 5. Capture final database state D1 inside the open transaction and compute exact state diff
                    after_state = self.capture_database_state(conn)
                    state_diff = self.compute_state_diff(before_state, after_state)

                    # 6. Invoke all PL/pgSQL domain invariant evaluation functions before rolling back the sandbox transaction
                    invariants_result = self._evaluate_all_invariants(conn, invariant_funcs)
                    conn.rollback()

        except Exception as infra_exc:
            if conn:
                try:
                    conn.rollback()
                except Exception:
                    pass
            raise RuntimeError(f"Harness infrastructure error outside candidate execution: {infra_exc}") from infra_exc
        finally:
            if conn:
                conn.close()

        latency_ms = (time.time() - start_time) * 1000.0
        verdict = scenario_verifier.evaluate_result(
            runtime_error=runtime_error,
            affected_rows=affected_rows,
            invariants_result=invariants_result,
            execution_plans=execution_plans,
            ast_analysis=ast_analysis,
            state_diff=state_diff,
            contract_override=contract_override,
            runtime_pgcode=runtime_pgcode,
        )

        return {
            "isolation_level": isolation_level,
            "latency_ms": round(latency_ms, 2),
            "runtime_error": runtime_error,
            "runtime_pgcode": runtime_pgcode,
            "invariants_result": invariants_result,
            "ast_analysis": ast_analysis,
            "state_diff": state_diff,
            "execution_plans": execution_plans,
            "verdict": verdict,
        }
