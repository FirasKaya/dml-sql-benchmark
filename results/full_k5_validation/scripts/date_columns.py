"""Date and time columns: which columns does the alternative-state comparison ignore, and what can that hide?

The alternative-state check (runner/harness.py, MultiStateChecker.normalized) compares the final database
of a candidate with that of the reference SQL and skips the columns in Harness.ignored_columns
(runner/harness.py, install_scenario): columns with a nextval default and every column whose type is
date or timestamp (with or without time zone). This script measures, for the 27 families of the main dataset and from
the family files only (schema.sql, requests.json, contract.json, invariants.sql; no database, no candidate SQL):

1. the ignored date/time columns, by type, table and family (time-of-day columns are listed apart: they are compared);
2. a mechanical class per ignored column:
     A  "stamp": DEFAULT now()/CURRENT_TIMESTAMP/... or written by reference SQL only with a clock expression;
     B  "request-determined": at least one reference transaction writes a value that does not come from the clock
        (a literal, NULL, or an expression over other columns);
     C  "never written": no clock default and no reference transaction writes it;
   and for class B the requests and families whose reference SQL writes such a value;
3. for every class-B write, what the main-state check (the contract, runner/verifier.py) does with that column:
   value listed in the contract (compared), column in unchecked_columns (not compared), or neither;
4. the business-rule checks (the named checks listed in paper_dolap/business_rule_checks.txt) whose code reads an ignored column.

Writes results/full_k5_validation/bound_and_date_checks/date_columns.json and date_columns.md. Run from the root of the repository:
    python3 -W ignore results/full_k5_validation/scripts/date_columns.py
"""
import json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

import sqlglot
from sqlglot import exp

sys.path.insert(0, ".")
from runner.scenario_requests import load_requests

O = Path("results/full_k5_validation/bound_and_date_checks"); O.mkdir(parents=True, exist_ok=True)
SCEN = Path("scenarios")
CLOCK = re.compile(r"\b(now\s*\(|current_timestamp|current_date|current_time|clock_timestamp|statement_timestamp|"
                   r"transaction_timestamp|localtimestamp|localtime|timeofday)", re.I)
AUDIT = Path("results/full_k5_validation/paper_dolap/business_rule_checks.txt").read_text(encoding="utf-8")
CHECKS = defaultdict(list)
for m in re.finditer(r"^(\d\d)\|([A-Za-z0-9_]+)\|[ABKCD]\|", AUDIT, re.M):
    CHECKS[m.group(1)].append(m.group(2))


def type_class(dtype: exp.DataType) -> str:
    """'timestamp', 'timestamptz', 'date' are ignored by the harness (information_schema data_type LIKE 'timestamp%'
    or = 'date'); 'time' and 'interval' are compared."""
    t = dtype.this
    T = exp.DataType.Type
    if t in (T.TIMESTAMP, T.TIMESTAMPNTZ, T.DATETIME): return "timestamp"
    if t in (T.TIMESTAMPTZ, T.TIMESTAMPLTZ): return "timestamptz"
    if t in (T.DATE, T.DATE32): return "date"
    if t in (T.TIME, T.TIMETZ): return "time"
    if t == T.INTERVAL: return "interval"
    return ""


def schema_columns(family: str):
    """{table: {column: {"type", "default"}}} for all columns, in declaration order, parsed from schema.sql."""
    out = {}
    for st in sqlglot.parse((SCEN / family / "schema.sql").read_text(encoding="utf-8"), read="postgres"):
        if not isinstance(st, exp.Create) or (st.args.get("kind") or "").upper() != "TABLE": continue
        sch = st.this
        if not isinstance(sch, exp.Schema): continue
        cols = {}
        for c in sch.expressions:
            if not isinstance(c, exp.ColumnDef): continue
            default = None
            for cons in c.args.get("constraints") or []:
                if isinstance(cons.kind, exp.DefaultColumnConstraint):
                    default = cons.kind.this.sql(dialect="postgres")
            kind = c.args.get("kind")
            cols[c.name.lower()] = {"type": type_class(kind) if kind is not None else "",
                                    "sql_type": kind.sql(dialect="postgres") if kind is not None else "",
                                    "default": default}
        out[sch.this.name.lower()] = cols
    return out


def strip_alias(e):
    return e.this if isinstance(e, exp.Alias) else e


def value_kind(e) -> str:
    if e is None: return "unresolved"
    s = e.sql(dialect="postgres")
    if s.strip().upper() == "DEFAULT": return "default"
    if CLOCK.search(s): return "clock"
    if isinstance(e, exp.Null): return "null"
    if not list(e.find_all(exp.Column)): return "literal"
    return "expression"


def writes_of(sql: str, cols):
    """All explicit writes of the reference SQL: (table, column, kind, expression text). An INSERT that omits a
    column is reported with kind 'omitted' (the column takes its default or NULL)."""
    out = []
    for st in sqlglot.parse(sql, read="postgres"):
        if st is None: continue
        for node in st.find_all(exp.Update):
            tbl = node.this.name.lower() if isinstance(node.this, exp.Table) else ""
            for eq in node.expressions:
                if isinstance(eq, exp.EQ) and isinstance(eq.this, exp.Column):
                    out.append((tbl, eq.this.name.lower(), value_kind(eq.expression), eq.expression.sql(dialect="postgres")))
                else:
                    out.append((tbl, "?", "unresolved", eq.sql(dialect="postgres")))
        for node in st.find_all(exp.Insert):
            target = node.this
            if isinstance(target, exp.Schema):
                tbl = target.this.name.lower(); names = [i.name.lower() for i in target.expressions]
            else:
                tbl = target.name.lower(); names = list(cols.get(tbl, {}))
            src = node.expression
            rows = []
            if isinstance(src, exp.Values):
                rows = [list(t.expressions) if isinstance(t, exp.Tuple) else [t] for t in src.expressions]
            elif src is not None:
                def branches(q):                                   # every SELECT branch of a UNION is one row
                    while isinstance(q, (exp.Subquery, exp.Paren)): q = q.this
                    if isinstance(q, exp.SetOperation): return branches(q.this) + branches(q.expression)
                    return [q] if isinstance(q, exp.Select) else []
                rows = [[strip_alias(x) for x in sel.expressions] for sel in branches(src)]
            for row in rows:
                star = any(isinstance(x, exp.Star) or (isinstance(x, exp.Column) and isinstance(x.this, exp.Star)) for x in row)
                for i, name in enumerate(names):
                    e = None if star or i >= len(row) else row[i]
                    out.append((tbl, name, value_kind(e), e.sql(dialect="postgres") if e is not None else ""))
            if not rows:
                for name in names: out.append((tbl, name, "unresolved", ""))
            for name in cols.get(tbl, {}):
                if name not in names: out.append((tbl, name, "omitted", ""))
            conflict = node.args.get("conflict")
            if conflict is not None:
                for eq in conflict.expressions or []:
                    if isinstance(eq, exp.EQ) and isinstance(eq.this, exp.Column):
                        out.append((tbl, eq.this.name.lower(), value_kind(eq.expression), eq.expression.sql(dialect="postgres")))
        for node in st.find_all(exp.Merge):
            out.append(("?", "?", "unresolved", "MERGE"))
    return out


def contract_treatment(contract, family_contract, tbl, col):
    """What the main-state check does with (tbl, col) for this request (runner/verifier.py, evaluate_result)."""
    active = dict(family_contract); active.update(contract)
    listed = False
    for pk, vals in (active.get("expected_final_state", {}).get(tbl) or {}).items():
        if isinstance(vals, dict) and col in vals: listed = True
    for row in active.get("expected_inserted_rows", {}).get(tbl) or []:
        if col in row: listed = True
    if listed: return "value_compared"
    if col in (active.get("unchecked_columns", {}).get(tbl) or []): return "unchecked"
    return "not_listed"


def check_blocks(family: str):
    """{check name: code block}: the text of invariants.sql between the previous check name and this one."""
    text = (SCEN / family / "invariants.sql").read_text(encoding="utf-8")
    text = re.sub(r"--[^\n]*", "", text)
    pos = sorted((text.find(n), n) for n in CHECKS[family[:2]] if text.find(n) >= 0)
    blocks, start = {}, 0
    for p, n in pos:
        blocks[n] = text[start:p]; start = p
    return blocks, [n for n in CHECKS[family[:2]] if text.find(n) < 0]


R = load_requests()
fam_out, columns, b_writes, parse_errors, unresolved = {}, [], [], [], []
compared_time_cols = []
req_total = Counter(); req_b = defaultdict(set); req_clock = defaultdict(set)
check_hits = []; checks_missing = []
for family in sorted(R):
    cols = schema_columns(family)
    fc = json.loads((SCEN / family / "contract.json").read_text(encoding="utf-8"))
    ign = {(t, c): v for t, cs in cols.items() for c, v in cs.items() if v["type"] in ("timestamp", "timestamptz", "date")}
    for t, cs in cols.items():
        for c, v in cs.items():
            if v["type"] in ("time", "interval"):
                compared_time_cols.append({"family": family, "table": t, "column": c, "type": v["type"]})
    per_col = {k: {"clock": set(), "value": set(), "omitted": set(), "kinds": Counter()} for k in ign}
    for r in R[family]:
        req_total[r["category"]] += 1
        try:
            ws = writes_of(r["reference_sql"], cols)
        except Exception as e:                       # noqa: BLE001
            parse_errors.append({"family": family, "req_id": r["req_id"], "error": str(e)[:200]}); continue
        for t, c, kind, text in ws:
            if kind == "unresolved": unresolved.append({"family": family, "req_id": r["req_id"], "table": t, "column": c, "text": text[:120]})
            if (t, c) not in ign: continue
            pc = per_col[(t, c)]
            if kind in ("clock", "default"):
                # DEFAULT keyword: clock only if the column default is a clock expression
                if kind == "clock" or CLOCK.search(ign[(t, c)]["default"] or ""):
                    pc["clock"].add(r["req_id"]); req_clock[r["category"]].add((family, r["req_id"]))
            elif kind == "omitted":
                pc["omitted"].add(r["req_id"])
            elif kind in ("literal", "null", "expression"):
                pc["value"].add(r["req_id"]); pc["kinds"][kind] += 1
                req_b[r["category"]].add((family, r["req_id"]))
                b_writes.append({"family": family, "req_id": r["req_id"], "category": r["category"], "table": t, "column": c,
                                 "kind": kind, "expression": text[:160],
                                 "main_state": contract_treatment(r["contract"], fc, t, c)})
    n = Counter()
    for (t, c), v in sorted(ign.items()):
        pc = per_col[(t, c)]
        clock_default = bool(CLOCK.search(v["default"] or ""))
        cls = "B" if pc["value"] else ("A" if clock_default or pc["clock"] else "C")
        n[cls] += 1
        columns.append({"family": family, "table": t, "column": c, "type": v["type"], "default": v["default"],
                        "clock_default": clock_default, "class": cls,
                        "requests_writing_clock_value": len(pc["clock"]), "requests_writing_other_value": len(pc["value"]),
                        "other_value_kinds": dict(pc["kinds"])})
    blocks, missing = check_blocks(family)
    checks_missing += [{"family": family, "check": m} for m in missing]
    names = {c for _, c in ign}
    for name, block in blocks.items():
        hit = sorted(c for c in names if re.search(rf"\b{re.escape(c)}\b", block, re.I))
        if hit:
            cls_of = {x["column"]: x["class"] for x in columns if x["family"] == family}
            check_hits.append({"family": family, "check": name, "columns": hit,
                               "classes": sorted({cls_of[c] for c in hit})})
    fam_out[family] = {"ignored_date_time_columns": len(ign), "tables_with_such_columns": len({t for t, _ in ign}),
                       "class_A": n["A"], "class_B": n["B"], "class_C": n["C"],
                       "checks": len(CHECKS[family[:2]]),
                       "checks_reading_an_ignored_column": sum(1 for h in check_hits if h["family"] == family)}

# Over all requests: does any contract list a value of an ignored column, and which contracts leave one unchecked?
IGN = {(c["family"], c["table"], c["column"]) for c in columns}
listed_reqs, unchecked_reqs, unchecked_cols, listed_examples = set(), set(), set(), []
for family in sorted(R):
    fc = json.loads((SCEN / family / "contract.json").read_text(encoding="utf-8"))
    for r in R[family]:
        active = dict(fc); active.update(r["contract"])
        for t, c in [(t, c) for f, t, c in IGN if f == family]:
            tr = contract_treatment(r["contract"], fc, t, c)
            if tr == "value_compared":
                listed_reqs.add((family, r["req_id"])); listed_examples.append(f'{family}.{r["req_id"]}.{t}.{c}')
            if c in (active.get("unchecked_columns", {}).get(t) or []):
                unchecked_reqs.add((family, r["req_id"])); unchecked_cols.add((family, t, c))
b_cols = {(c["family"], c["table"], c["column"]) for c in columns if c["class"] == "B"}
b_read_by_check = sorted({f"{h['family']}.{c}" for h in check_hits for c in h["columns"]
                          if any((h["family"], t, c) in b_cols for _, t, _ in b_cols)})
non_null = [w for w in b_writes if w["kind"] != "null"]
cls = Counter(c["class"] for c in columns)
typ = Counter(c["type"] for c in columns)
bw_req = {(w["family"], w["req_id"]) for w in b_writes}
treat_req = defaultdict(set)
for w in b_writes: treat_req[w["main_state"]].add((w["family"], w["req_id"]))
only_unprotected = bw_req - treat_req["value_compared"]
result = {
    "source": "schema.sql, requests.json (reference SQL, contracts), contract.json, invariants.sql of the 27 families; no database",
    "rule": "ignored in the alternative-state comparison: columns of type date or timestamp (with or without time zone); "
            "runner/harness.py: Harness.install_scenario, used by MultiStateChecker.normalized",
    "families": len(R), "requests": sum(req_total.values()), "requests_by_category": dict(req_total),
    "ignored_columns": {"total": len(columns), "by_type": dict(typ),
                        "tables": len({(c["family"], c["table"]) for c in columns}),
                        "families_with_such_columns": len({c["family"] for c in columns})},
    "compared_time_of_day_or_interval_columns": compared_time_cols,
    "by_class": {"A_stamp": cls["A"], "B_request_determined": cls["B"], "C_never_written": cls["C"]},
    "class_A_detail": {"with_clock_default": sum(1 for c in columns if c["class"] == "A" and c["clock_default"]),
                       "clock_written_only": sum(1 for c in columns if c["class"] == "A" and not c["clock_default"])},
    "class_B": {"columns": [f'{c["family"]}.{c["table"]}.{c["column"]}' for c in columns if c["class"] == "B"],
                "families": len({c["family"] for c in columns if c["class"] == "B"}),
                "requests_all": len(bw_req),
                "requests_feasible": len(req_b["FEASIBLE"]), "requests_infeasible": len(req_b["INFEASIBLE"]),
                "requests_ambiguous": len(req_b["AMBIGUOUS"]),
                "writes": len(b_writes), "writes_by_kind": dict(Counter(w["kind"] for w in b_writes)),
                "writes_by_main_state_treatment": dict(Counter(w["main_state"] for w in b_writes)),
                "requests_with_a_value_compared_write": len(treat_req["value_compared"]),
                "requests_with_no_value_compared_write": len(only_unprotected),
                "columns_whose_only_other_value_is_null": [f'{c["family"]}.{c["table"]}.{c["column"]}' for c in columns
                                                            if c["class"] == "B" and set(c["other_value_kinds"]) == {"null"}],
                "non_null_value": {"columns": len({(w["family"], w["table"], w["column"]) for w in non_null}),
                                   "families": len({w["family"] for w in non_null}),
                                   "requests_all": len({(w["family"], w["req_id"]) for w in non_null}),
                                   "requests_feasible": len({(w["family"], w["req_id"]) for w in non_null if w["category"] == "FEASIBLE"})},
                "columns_read_by_a_business_rule_check": b_read_by_check},
    "main_state_contracts": {"requests_whose_contract_lists_a_value_of_an_ignored_column": len(listed_reqs),
                             "examples": listed_examples[:10],
                             "requests_whose_contract_leaves_an_ignored_column_unchecked": len(unchecked_reqs),
                             "ignored_columns_named_in_unchecked_columns": len(unchecked_cols),
                             "ignored_columns_named_in_unchecked_columns_list": sorted(".".join(x) for x in unchecked_cols)},
    "requests_with_a_clock_write": {k: len(v) for k, v in req_clock.items()},
    "business_rule_checks": {"total": sum(len(CHECKS[f[:2]]) for f in R),
                             "reading_an_ignored_column": len(check_hits),
                             "families": len({h["family"] for h in check_hits}),
                             "reading_a_class_B_column": sum(1 for h in check_hits if "B" in h["classes"]),
                             "names_not_found_in_file": checks_missing},
    "parse_errors": parse_errors, "unresolved_writes": len(unresolved), "unresolved_examples": unresolved[:20],
    "by_family": fam_out, "columns": columns, "class_B_writes": b_writes, "checks_reading_an_ignored_column": check_hits,
}
(O / "date_columns.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")

ic, cb, bc = result["ignored_columns"], result["class_B"], result["business_rule_checks"]
L = ["# Date and time columns that the alternative-state comparison ignores", "",
     "Source: family files only (schema.sql, reference SQL and contracts, invariants.sql); no database, no candidate SQL.",
     "Classification is mechanical (see the script header); numbers are in `date_columns.json`.", "",
     f"- Ignored columns (type date or timestamp): **{ic['total']}** in {ic['tables']} tables of {ic['families_with_such_columns']} "
     f"of the {result['families']} families ({', '.join(f'{k}: {v}' for k, v in sorted(typ.items()))}). "
     f"Time-of-day or interval columns, which are compared: {len(compared_time_cols)}.",
     f"- Class A (clock stamp): **{cls['A']}** ({result['class_A_detail']['with_clock_default']} with a clock default, "
     f"{result['class_A_detail']['clock_written_only']} written by reference SQL only with a clock expression).",
     f"- Class B (a reference transaction writes a value that does not come from the clock): **{cls['B']}** columns in "
     f"{cb['families']} families; {cb['requests_all']} of {result['requests']} requests "
     f"({cb['requests_feasible']} of {req_total['FEASIBLE']} feasible).",
     f"- Class C (no clock default, never written by reference SQL): **{cls['C']}**.",
     f"- Main state: of the {cb['writes']} class-B writes, the contract treats the column as "
     f"{', '.join(f'{k}: {v}' for k, v in sorted(cb['writes_by_main_state_treatment'].items()))}.",
     f"- Over all {result['requests']} requests, contracts that list a value of an ignored column: "
     f"**{result['main_state_contracts']['requests_whose_contract_lists_a_value_of_an_ignored_column']}**; contracts that name an "
     f"ignored column in unchecked_columns: {result['main_state_contracts']['requests_whose_contract_leaves_an_ignored_column_unchecked']} "
     f"({result['main_state_contracts']['ignored_columns_named_in_unchecked_columns']} columns).",
     f"- Class-B writes of a value other than NULL: {cb['non_null_value']['columns']} columns in {cb['non_null_value']['families']} "
     f"family, {cb['non_null_value']['requests_all']} requests ({cb['non_null_value']['requests_feasible']} feasible). "
     f"Class-B columns read by a business-rule check: {', '.join(cb['columns_read_by_a_business_rule_check']) or 'none'}.",
     f"- Business-rule checks whose code reads an ignored column: **{bc['reading_an_ignored_column']}** of {bc['total']} "
     f"in {bc['families']} families ({bc['reading_a_class_B_column']} read a class-B column).", "",
     "## Class B columns", "", "| Family | Table.column | Type | Requests | Kinds of value | Main-state treatment |",
     "| :--- | :--- | :--- | ---: | :--- | :--- |"]
for c in columns:
    if c["class"] != "B": continue
    tr = Counter(w["main_state"] for w in b_writes if (w["family"], w["table"], w["column"]) == (c["family"], c["table"], c["column"]))
    L.append(f'| {c["family"]} | {c["table"]}.{c["column"]} | {c["type"]} | {c["requests_writing_other_value"]} | '
             f'{", ".join(f"{k}: {v}" for k, v in sorted(c["other_value_kinds"].items()))} | '
             f'{", ".join(f"{k}: {v}" for k, v in sorted(tr.items()))} |')
L += ["", "## Ignored columns by family", "", "| Family | Columns | Tables | A | B | C | Checks reading one |",
      "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |"]
for f, v in fam_out.items():
    if v["ignored_date_time_columns"]:
        L.append(f'| {f} | {v["ignored_date_time_columns"]} | {v["tables_with_such_columns"]} | {v["class_A"]} | {v["class_B"]} | '
                 f'{v["class_C"]} | {v["checks_reading_an_ignored_column"]} |')
L += ["", "## Business-rule checks that read an ignored column", "", "| Family | Check | Columns |", "| :--- | :--- | :--- |"]
for h in check_hits:
    L.append(f'| {h["family"]} | {h["check"]} | {", ".join(h["columns"])} |')
L += ["", f"Parse errors: {len(parse_errors)}; writes that could not be resolved to a value: {len(unresolved)}."]
(O / "date_columns.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L[:16]))
print(f"parse errors: {len(parse_errors)}; unresolved writes: {len(unresolved)}; check names not found: {len(checks_missing)}")
