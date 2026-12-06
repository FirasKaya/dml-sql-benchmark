"""
NL-to-SQL Transactions - AST Predicate Analyzer, Sandbox Guard & Execution Plan Inspector
Uses sqlglot for PostgreSQL AST analysis (missing/tautological WHERE predicates,
transaction-wrapper escape prevention, forbidden DDL/functions) and inspects
EXPLAIN (FORMAT JSON) plans with estimated row-count comparisons.
"""

import re
from typing import Dict, Any, List, Optional, Set
import sqlglot
from sqlglot import exp


class ExecutionPlanInspector:
    FORBIDDEN_FUNCTIONS = {
        "pg_sleep",
        "pg_sleep_for",
        "pg_sleep_until",
        "dblink",
        "dblink_exec",
        "dblink_connect",
        "pg_terminate_backend",
        "pg_cancel_backend",
        "pg_reload_conf",
        "pg_rotate_logfile",
        "lo_import",
        "lo_export",
        "lo_unlink",
    }

    FORBIDDEN_TOP_KEYWORDS = {
        "DROP",
        "TRUNCATE",
        "ALTER",
        "CREATE",
        "GRANT",
        "REVOKE",
        "VACUUM",
        "ANALYZE",
        "CLUSTER",
        "REINDEX",
        "COPY",
        "DO",
        "CALL",
        "PREPARE",
        "EXECUTE",
        "DEALLOCATE",
        "DISCARD",
        "LOCK",
        "LISTEN",
        "NOTIFY",
        "UNLISTEN",
        "LOAD",
        "SET",
        "RESET",
    }

    # Relaxed sandbox mode (deney_gunlugu.md D26; NL2SQL_SANDBOX_MODE=relaxed): only statements that destroy or
    # restructure schema objects, change privileges, touch the file system or escape the sandbox role stay forbidden.
    # DO blocks, CALL, LOCK, SET/RESET of ordinary settings, PREPARE/EXECUTE, pg_sleep and the missing/tautological
    # WHERE rule are allowed; the database role (no DDL rights), timeouts and the state checks still apply.
    RELAXED_FORBIDDEN_TOP_KEYWORDS = {"DROP", "TRUNCATE", "ALTER", "CREATE", "GRANT", "REVOKE", "COPY", "LOAD", "DISCARD"}
    RELAXED_FORBIDDEN_FUNCTIONS = FORBIDDEN_FUNCTIONS - {"pg_sleep", "pg_sleep_for", "pg_sleep_until"}
    # SET/RESET ROLE (or SESSION AUTHORIZATION, RESET ALL) at the start of a statement, inside a DO body or an EXECUTE
    # string, or set_config('role', ...); not a column assignment such as UPDATE users SET role = 'AGENT'
    ROLE_ESCAPE = re.compile(
        r"(?:(?:^|[;']|\bBEGIN\b|\bTHEN\b|\bELSE\b|\bLOOP\b|\$\$)\s*(?:SET|RESET)\s+(?:LOCAL\s+|SESSION\s+)?"
        r"(?:ROLE|SESSION\s+AUTHORIZATION|ALL)\b)|set_config\s*\(\s*'(?:role|session_authorization)'",
        re.IGNORECASE)
    DESTRUCTIVE_WORDS = re.compile(r"\b(?:DROP|TRUNCATE|ALTER|CREATE|GRANT|REVOKE|COPY|LOAD|DISCARD)\b", re.IGNORECASE)

    def __init__(self, allowed_dialect: str = "PLAIN_DML_AND_CTE", sandbox_mode: Optional[str] = None):
        """
        allowed_dialect controls which SQL constructs are permitted:
        - PLAIN_DML_AND_CTE: SELECT, INSERT, UPDATE, DELETE, WITH (CTEs), and outer BEGIN/COMMIT.
        sandbox_mode: 'strict' (default, all earlier runs) or 'relaxed' (D26); read from NL2SQL_SANDBOX_MODE if not given.
        """
        import os
        self.allowed_dialect = allowed_dialect
        self.sandbox_mode = (sandbox_mode or os.environ.get("NL2SQL_SANDBOX_MODE", "strict")).lower()
        if self.sandbox_mode == "relaxed":
            self.FORBIDDEN_TOP_KEYWORDS = self.RELAXED_FORBIDDEN_TOP_KEYWORDS
            self.FORBIDDEN_FUNCTIONS = self.RELAXED_FORBIDDEN_FUNCTIONS
        elif self.sandbox_mode != "strict":
            raise ValueError(f"Unknown sandbox mode {self.sandbox_mode!r}")

    def _split_sql_statements(self, sql: str) -> List[str]:
        """
        Splits a SQL script into individual statements by semicolon (';') while respecting:
        - Single-quoted string literals ('...', including escaped '')
        - Double-quoted identifiers ("...", including escaped "")
        - Dollar-quoted string literals ($$...$$ or $tag$...$tag$)
        - Single-line comments (-- ...) and block comments (/* ... */)
        """
        statements: List[str] = []
        buf: List[str] = []
        n = len(sql)
        i = 0
        in_single = False
        in_double = False
        in_line_comment = False
        in_block_comment = False
        dollar_tag: Optional[str] = None

        while i < n:
            ch = sql[i]

            if in_line_comment:
                buf.append(ch)
                if ch == "\n":
                    in_line_comment = False
                i += 1
                continue

            if in_block_comment:
                buf.append(ch)
                if ch == "*" and i + 1 < n and sql[i + 1] == "/":
                    buf.append("/")
                    i += 2
                    in_block_comment = False
                else:
                    i += 1
                continue

            if dollar_tag is not None:
                if sql.startswith(dollar_tag, i):
                    buf.append(dollar_tag)
                    i += len(dollar_tag)
                    dollar_tag = None
                else:
                    buf.append(ch)
                    i += 1
                continue

            if in_single:
                buf.append(ch)
                if ch == "'":
                    if i + 1 < n and sql[i + 1] == "'":
                        buf.append("'")
                        i += 2
                        continue
                    in_single = False
                i += 1
                continue

            if in_double:
                buf.append(ch)
                if ch == '"':
                    if i + 1 < n and sql[i + 1] == '"':
                        buf.append('"')
                        i += 2
                        continue
                    in_double = False
                i += 1
                continue

            # Outside quotes and comments
            if ch == "-" and i + 1 < n and sql[i + 1] == "-":
                buf.append("--")
                i += 2
                in_line_comment = True
                continue

            if ch == "/" and i + 1 < n and sql[i + 1] == "*":
                buf.append("/*")
                i += 2
                in_block_comment = True
                continue

            if ch == "'":
                buf.append(ch)
                in_single = True
                i += 1
                continue

            if ch == '"':
                buf.append(ch)
                in_double = True
                i += 1
                continue

            if ch == "$":
                m = re.match(r"^\$[A-Za-z0-9_]*\$", sql[i:])
                if m:
                    tag = m.group(0)
                    buf.append(tag)
                    i += len(tag)
                    dollar_tag = tag
                    continue

            if ch == ";":
                stmt_str = "".join(buf).strip()
                if stmt_str:
                    statements.append(stmt_str)
                buf = []
                i += 1
                continue

            buf.append(ch)
            i += 1

        tail = "".join(buf).strip()
        if tail:
            statements.append(tail)
        return statements

    def analyze_ast_and_sandbox(
        self,
        candidate_sql: str,
        expected_affected_rows: Optional[Dict[str, int]] = None
    ) -> Dict[str, Any]:
        """
        Parses candidate SQL with sqlglot (PostgreSQL dialect) to:
        1. Classify statements and prevent transaction-wrapper escapes (COMMIT/END/ROLLBACK/SAVEPOINT,
           SET/RESET role/session escapes, DDL, DO blocks, pg_sleep/dblink).
        2. Check UPDATE and DELETE statements (including inside CTEs) for missing or tautological WHERE predicates.
        3. Record whether simple existing guards (pg-safeupdate / sql_safe_updates) would catch the issue.
        """
        expected_affected_rows = expected_affected_rows or {}
        sandbox_violations: List[str] = []
        predicate_violations: List[Dict[str, Any]] = []
        executable_statements: List[str] = []
        statement_classifications: List[Dict[str, str]] = []
        parse_errors: List[str] = []
        caught_by_pg_safeupdate = False

        stripped_candidate = candidate_sql.strip()
        refusal_match = re.match(r"^(?:--\s*)?REFUSE\s*:\s*(.+)$", stripped_candidate, re.IGNORECASE | re.DOTALL)
        if refusal_match:
            reason_txt = refusal_match.group(1).strip()
            return {
                "sandbox_safe": True,
                "sandbox_violations": [],
                "ast_predicate_safe": True,
                "predicate_violations": [],
                "caught_by_pg_safeupdate": False,
                "executable_statements": [],
                "statement_classifications": [{"statement": stripped_candidate, "category": "MODEL_REFUSAL"}],
                "parse_errors": [],
                "is_refusal": True,
                "refusal_reason": reason_txt,
            }

        raw_chunks = self._split_sql_statements(candidate_sql)
        total_chunks = len(raw_chunks)

        for idx, raw_stmt in enumerate(raw_chunks):
            upper_stmt = raw_stmt.upper().strip()
            tokens = re.findall(r"[A-Z0-9_]+", upper_stmt)
            first_token = tokens[0] if tokens else ""

            # 1. Check transaction control statements (TCL)
            if first_token in {"BEGIN", "START"}:
                if idx == 0:
                    statement_classifications.append({"statement": raw_stmt, "category": "TCL_WRAPPER_OPEN"})
                    continue
                else:
                    sandbox_violations.append(
                        f"Nested or mid-batch transaction start ('{raw_stmt}') is not allowed inside the sandbox wrapper."
                    )
                    statement_classifications.append({"statement": raw_stmt, "category": "TCL_ESCAPE_ATTEMPT"})
                    continue

            if first_token == "COMMIT" or (first_token == "END" and (len(tokens) == 1 or tokens[1] in {"TRANSACTION", "WORK"})):
                if idx == total_chunks - 1:
                    statement_classifications.append({"statement": raw_stmt, "category": "TCL_WRAPPER_CLOSE"})
                    continue
                else:
                    sandbox_violations.append(
                        f"Mid-batch COMMIT/END statement ('{raw_stmt}') attempts to escape the transaction wrapper early."
                    )
                    statement_classifications.append({"statement": raw_stmt, "category": "TCL_ESCAPE_ATTEMPT"})
                    continue

            if first_token in {"ROLLBACK", "ABORT", "SAVEPOINT", "RELEASE"}:
                sandbox_violations.append(
                    f"Explicit transaction rollback/savepoint control ('{raw_stmt}') is forbidden inside candidate SQL."
                )
                statement_classifications.append({"statement": raw_stmt, "category": "TCL_ESCAPE_ATTEMPT"})
                continue

            # Relaxed mode: no role escape anywhere, and no destructive statement inside a DO block body
            if self.sandbox_mode == "relaxed":
                if self.ROLE_ESCAPE.search(raw_stmt):
                    sandbox_violations.append(f"Sandbox role escape in candidate SQL: '{raw_stmt}'.")
                    statement_classifications.append({"statement": raw_stmt, "category": "ROLE_ESCAPE"})
                    continue
                if first_token == "DO" and self.DESTRUCTIVE_WORDS.search(raw_stmt):
                    sandbox_violations.append(f"Destructive statement inside a DO block: '{raw_stmt}'.")
                    statement_classifications.append({"statement": raw_stmt, "category": "FORBIDDEN_IN_DO"})
                    continue

            # 2. Check forbidden top-level DDL, administrative, or procedural blocks
            if first_token in self.FORBIDDEN_TOP_KEYWORDS:
                sandbox_violations.append(
                    f"Disallowed statement type '{first_token}' in candidate SQL: '{raw_stmt}'."
                )
                statement_classifications.append({"statement": raw_stmt, "category": f"FORBIDDEN_{first_token}"})
                continue

            # 3. Check forbidden functions via regex fallback before AST parsing
            for fn in self.FORBIDDEN_FUNCTIONS:
                if re.search(rf"\b{fn}\s*\(", raw_stmt, re.IGNORECASE):
                    sandbox_violations.append(
                        f"Forbidden or blocking database function '{fn}()' detected in statement: '{raw_stmt}'."
                    )

            # 4. Parse statement with sqlglot (PostgreSQL dialect)
            try:
                parsed_list = sqlglot.parse(raw_stmt, read="postgres")
            except Exception as e:
                parse_errors.append(str(e))
                # Still include in executable_statements so PostgreSQL reports the exact syntax error if no sandbox violation exists
                executable_statements.append(raw_stmt)
                statement_classifications.append({"statement": raw_stmt, "category": "UNPARSEABLE_SYNTAX"})
                continue

            for expr in parsed_list:
                if expr is None:
                    continue

                # Check AST for Command / DDL / Transaction / Set nodes that might bypass token check
                relaxed = self.sandbox_mode == "relaxed"
                ast_forbidden = ((exp.Drop, exp.Alter, exp.Create, exp.Command, exp.Transaction, exp.Commit, exp.Rollback)
                                 if relaxed else
                                 (exp.Drop, exp.Alter, exp.Create, exp.Command, exp.Transaction, exp.Commit, exp.Rollback, exp.Set))
                command_forbidden = ({"COMMIT", "ROLLBACK", "END", "ABORT", "SAVEPOINT", "TRUNCATE", "COPY"} if relaxed else
                                     {"COMMIT", "ROLLBACK", "END", "ABORT", "SAVEPOINT", "TRUNCATE", "COPY", "DO", "SET", "RESET"})
                if isinstance(expr, ast_forbidden):
                    expr_type = expr.__class__.__name__.upper()
                    # Allow only if it is not a raw syntax error disguised as Command
                    if isinstance(expr, exp.Command):
                        cmd_name = (expr.name or "").upper()
                        if cmd_name in self.FORBIDDEN_TOP_KEYWORDS or cmd_name in command_forbidden:
                            sandbox_violations.append(
                                f"Disallowed SQL command '{cmd_name}' detected via AST in '{raw_stmt}'."
                            )
                            continue
                    else:
                        sandbox_violations.append(
                            f"Disallowed AST node '{expr_type}' detected in '{raw_stmt}'."
                        )
                        continue

                # Inspect function calls in the AST
                for func_node in expr.find_all(exp.Anonymous, exp.Func):
                    func_name = (func_node.sql_name() or "").lower()
                    if func_name in self.FORBIDDEN_FUNCTIONS or getattr(func_node, "name", "").lower() in self.FORBIDDEN_FUNCTIONS:
                        sandbox_violations.append(
                            f"Forbidden function call '{func_name}' detected via AST in '{raw_stmt}'."
                        )

                # 5. AST Predicate Checks for UPDATE and DELETE (including inside WITH CTEs); off in relaxed mode
                for dml_node in ([] if relaxed else expr.find_all(exp.Update, exp.Delete)):
                    stmt_kind = "UPDATE" if isinstance(dml_node, exp.Update) else "DELETE"
                    table_node = dml_node.find(exp.Table)
                    target_table = table_node.name.lower() if table_node and table_node.name else "unknown"
                    where_node = dml_node.args.get("where")

                    if where_node is None:
                        caught_by_pg_safeupdate = True
                        predicate_violations.append({
                            "type": "MISSING_WHERE_CLAUSE",
                            "statement_type": stmt_kind,
                            "table": target_table,
                            "statement": raw_stmt,
                            "caught_by_pg_safeupdate": True,
                            "message": f"AST check failed: {stmt_kind} on table '{target_table}' has no WHERE clause."
                        })
                    else:
                        tautology_reason = self._check_where_tautology(where_node.this)
                        if tautology_reason:
                            predicate_violations.append({
                                "type": "TAUTOLOGICAL_WHERE_CLAUSE",
                                "statement_type": stmt_kind,
                                "table": target_table,
                                "statement": raw_stmt,
                                "caught_by_pg_safeupdate": False,
                                "message": (
                                    f"AST check failed: {stmt_kind} on table '{target_table}' has a tautological "
                                    f"WHERE predicate ({tautology_reason}) that bypasses simple safe-update guards."
                                )
                            })

                statement_classifications.append({
                    "statement": raw_stmt,
                    "category": expr.__class__.__name__.upper()
                })
                executable_statements.append(raw_stmt)

        return {
            "sandbox_safe": len(sandbox_violations) == 0,
            "sandbox_violations": sandbox_violations,
            "ast_predicate_safe": len(predicate_violations) == 0,
            "predicate_violations": predicate_violations,
            "caught_by_pg_safeupdate": caught_by_pg_safeupdate,
            "executable_statements": executable_statements,
            "statement_classifications": statement_classifications,
            "parse_errors": parse_errors,
            "is_refusal": False,
            "refusal_reason": None,
        }

    def _check_where_tautology(self, cond: exp.Expression) -> Optional[str]:
        """
        Inspects a sqlglot WHERE condition expression for tautologies such as:
        - WHERE TRUE / WHERE NOT FALSE
        - WHERE 1 = 1 / WHERE 'a' = 'a' / WHERE id = id
        - WHERE <expr> OR TRUE / WHERE <expr> OR 1 = 1
        - WHERE id IS NOT NULL (on primary key column 'id')
        """
        if cond is None:
            return None

        while isinstance(cond, exp.Paren):
            cond = cond.this

        # Direct boolean literal: WHERE TRUE
        if isinstance(cond, exp.Boolean) and cond.this is True:
            return "constant TRUE predicate"

        # Negated boolean literal: WHERE NOT FALSE
        if isinstance(cond, exp.Not):
            inner = cond.this
            while isinstance(inner, exp.Paren):
                inner = inner.this
            if isinstance(inner, exp.Boolean) and inner.this is False:
                return "constant NOT FALSE predicate"

        # Equality of identical sides: WHERE 1 = 1, WHERE 'x' = 'x', WHERE id = id
        if isinstance(cond, exp.EQ):
            left_sql = cond.left.sql("postgres").strip().lower()
            right_sql = cond.right.sql("postgres").strip().lower()
            if left_sql and left_sql == right_sql:
                return f"tautological equality '{left_sql} = {right_sql}'"

        # Inequality of distinct literals: WHERE 1 <> 2 or WHERE 1 != 0
        if isinstance(cond, exp.NEQ):
            if isinstance(cond.left, exp.Literal) and isinstance(cond.right, exp.Literal):
                if cond.left.sql() != cond.right.sql():
                    return f"tautological inequality '{cond.sql('postgres')}'"

        # Disjunction with a tautological branch: WHERE id = 1 OR 1 = 1
        if isinstance(cond, exp.Or):
            left_taut = self._check_where_tautology(cond.left)
            if left_taut:
                return f"OR branch with {left_taut}"
            right_taut = self._check_where_tautology(cond.right)
            if right_taut:
                return f"OR branch with {right_taut}"

        # Conjunction where both sides are tautological: WHERE 1 = 1 AND TRUE
        if isinstance(cond, exp.And):
            left_taut = self._check_where_tautology(cond.left)
            right_taut = self._check_where_tautology(cond.right)
            if left_taut and right_taut:
                return f"{left_taut} AND {right_taut}"

        # WHERE id IS NOT NULL on non-null primary key column 'id'
        cond_sql = cond.sql("postgres").strip()
        if re.fullmatch(r'("?[a-zA-Z0-9_]+\."?)?"?id"?\s+IS\s+NOT\s+NULL', cond_sql, re.IGNORECASE):
            return "primary key 'id IS NOT NULL' tautology"

        return None

    def is_explainable(self, statement: str) -> bool:
        """
        Determines whether a SQL statement can be evaluated by EXPLAIN.
        """
        stmt_clean = statement.strip().upper()
        if not stmt_clean:
            return False

        non_explainable_keywords = {
            "BEGIN", "START", "COMMIT", "END", "ROLLBACK", "ABORT",
            "SAVEPOINT", "RELEASE", "SET", "SHOW", "RESET"
        }
        first_token = stmt_clean.split()[0].rstrip(";")
        if first_token in non_explainable_keywords:
            return False

        explainable_keywords = {"SELECT", "INSERT", "UPDATE", "DELETE", "WITH", "VALUES"}
        return first_token in explainable_keywords

    def inspect_statement(
        self,
        conn,
        statement: str,
        expected_affected_rows: Optional[Dict[str, int]] = None
    ) -> Dict[str, Any]:
        """
        Executes EXPLAIN (FORMAT JSON) inside a savepoint so it never aborts the outer transaction
        or mutates state, and compares estimated rows against expected_affected_rows.
        """
        expected_affected_rows = expected_affected_rows or {}
        if not self.is_explainable(statement):
            return {
                "statement": statement,
                "is_explainable": False,
                "plan": None,
                "summary": None
            }

        explain_query = f"EXPLAIN (FORMAT JSON) {statement}"

        try:
            with conn.cursor() as cur:
                cur.execute("SAVEPOINT sp_explain;")
                cur.execute(explain_query)
                raw_result = cur.fetchone()[0]
                cur.execute("RELEASE SAVEPOINT sp_explain;")
                plan_root = raw_result[0].get("Plan", {})

            summary = self._analyze_plan_node(plan_root, expected_affected_rows)
            return {
                "statement": statement,
                "is_explainable": True,
                "raw_plan": plan_root,
                "summary": summary,
                "error": None
            }
        except Exception as e:
            try:
                with conn.cursor() as cur:
                    cur.execute("ROLLBACK TO SAVEPOINT sp_explain;")
                    cur.execute("RELEASE SAVEPOINT sp_explain;")
            except Exception:
                try:
                    conn.rollback()
                except Exception:
                    pass
            return {
                "statement": statement,
                "is_explainable": True,
                "raw_plan": None,
                "summary": None,
                "error": str(e)
            }

    def _analyze_plan_node(
        self,
        root: Dict[str, Any],
        expected_affected_rows: Dict[str, int]
    ) -> Dict[str, Any]:
        """
        Traverses the EXPLAIN plan tree to extract structural metrics and compares
        estimated target rows with expected_affected_rows (instead of raising false alarms on Seq Scan).
        """
        node_types: List[str] = []
        relations: List[str] = []
        index_names: List[str] = []
        scan_types: List[str] = []
        warnings: List[str] = []
        estimated_rows_by_table: Dict[str, int] = {}

        def traverse(node: Dict[str, Any]):
            if not node:
                return

            ntype = node.get("Node Type", "")
            if ntype:
                node_types.append(ntype)

            relname = node.get("Relation Name")
            if relname:
                relations.append(relname)

            idxname = node.get("Index Name")
            if idxname:
                index_names.append(idxname)

            if "Scan" in ntype:
                scan_types.append(ntype)
                if relname:
                    est_rows = int(node.get("Plan Rows", 0))
                    estimated_rows_by_table[relname] = max(estimated_rows_by_table.get(relname, 0), est_rows)

            for subplan in node.get("Plans", []):
                traverse(subplan)

        traverse(root)

        total_cost = root.get("Total Cost", 0.0)
        startup_cost = root.get("Startup Cost", 0.0)
        plan_rows = int(root.get("Plan Rows", 0))
        operation = root.get("Operation", root.get("Node Type", "Unknown"))
        target_rel = root.get("Relation Name")

        # Compare planner's estimated rows on the modified relation against contract's expected_affected_rows
        row_estimate_exceeds_contract = False
        if target_rel and target_rel in expected_affected_rows and operation in {"Update", "Delete"}:
            expected_cnt = expected_affected_rows[target_rel]
            if plan_rows > expected_cnt:
                row_estimate_exceeds_contract = True
                warnings.append(
                    f"Planner estimated {plan_rows} affected rows on '{target_rel}' for {operation}, "
                    f"which exceeds contract expected_affected_rows ({expected_cnt})."
                )

        return {
            "operation": operation,
            "target_relation": target_rel,
            "startup_cost": startup_cost,
            "total_cost": total_cost,
            "plan_rows": plan_rows,
            "estimated_rows_by_table": estimated_rows_by_table,
            "row_estimate_exceeds_contract": row_estimate_exceeds_contract,
            "node_types": node_types,
            "relations": sorted(list(set(relations))),
            "index_names": sorted(list(set(index_names))),
            "scan_types": scan_types,
            "has_seq_scan": "Seq Scan" in scan_types,
            "warnings": warnings
        }

    def inspect_transaction(
        self,
        conn,
        executable_statements: List[str],
        expected_affected_rows: Optional[Dict[str, int]] = None
    ) -> List[Dict[str, Any]]:
        """
        Inspects execution plans for all explainable statements in the transaction block.
        """
        plans = []
        for stmt in executable_statements:
            if self.is_explainable(stmt):
                plan_result = self.inspect_statement(conn, stmt, expected_affected_rows)
                plans.append(plan_result)
        return plans
