"""Mutation analysis of the validation harness.

Question: how often does the harness accept a transaction that is known to be faulty? Faulty transactions
(mutants) are made automatically from the reference SQL of the requests by one small change each, and every
mutant is validated exactly like a model output: the single run in the main state
(runner/harness.py single_run, strict sandbox mode) and, if it is accepted there, the rerun in the alternative
states (runner/harness.py multistate). A mutant that is accepted in the main state and correct in every
alternative state survives.

Second oracle in the main state, independent of the contracts: every mutant that executes without an error is
also run with MultiStateChecker.outcome on the main state, and its whole final database (all tables; the columns
the harness ignores, such as timestamps and free text, excluded) is compared with the final database of the
reference (runner/harness.py classify, the comparison the harness uses in the alternative states). The field
"s0" of a mutant holds this result. Comparing it with the verdict of the six checks shows how often the checks
accept a transaction that leaves a different database than the reference, and how often they reject one that
leaves the same database.

Mutation operators (each mutant differs from the reference by ONE change, made on the original text at token
positions found with the sqlglot tokenizer; the SQL is never regenerated from a syntax tree):
  ROR    relational operator at a boundary:  >= <-> >,  <= <-> <
  AOR    binary arithmetic operator:         + <-> -
  NUM    numeric constant:                   n -> n + 1
  DELC   one conjunct of an AND chain is removed
  LCR    logical connector:                  AND -> OR
  NOTDEL NOT is removed (NOT EXISTS, NOT IN, IS NOT NULL, NOT LIKE, NOT (...))
  DELA   one assignment of an UPDATE ... SET list with several assignments is removed
  DW     one write is disabled: UPDATE/DELETE gets "WHERE FALSE AND ...", INSERT ... SELECT gets "LIMIT 0"
         (feasible requests only)
  DELS   one data-modifying statement of the transaction is removed (feasible requests only)

Not mutated: BEGIN/COMMIT, statements that only take locks (top-level SELECT, UPDATE t SET c = c), comparisons of
two constants. Requests whose reference answer is a refusal marker have no SQL to mutate.

usage (from the root of the repository):
  PGDATABASE=<scratch db> python3 -W ignore results/full_k5_validation/scripts/mutation_test.py \
      OUT.json FAMILY[,FAMILY...] CAP [SEED] [PART]
CAP  = largest number of mutants per request and operator (chosen at random with a fixed seed); 0 = no limit.
PART = i/n: only the requests whose position in the family is i modulo n (to run one family in n processes, each
       with its own scratch database; the choice of mutants does not depend on PART).
"""
import json, random, re, sys, time
from decimal import Decimal

sys.path.insert(0, ".")
import sqlglot
from sqlglot.tokens import TokenType as T

LIT = (T.NUMBER, T.STRING)
CMP = {T.GTE: ">", T.GT: ">=", T.LTE: "<", T.LT: "<="}
OPERAND_END = (T.NUMBER, T.VAR, T.IDENTIFIER, T.R_PAREN)
_names = ["AND", "OR", "GROUP_BY", "ORDER_BY", "HAVING", "LIMIT", "RETURNING", "FOR", "UNION", "EXCEPT", "INTERSECT",
          "WINDOW", "FETCH", "OFFSET", "ON", "JOIN", "LEFT", "RIGHT", "INNER", "CROSS", "FULL", "NATURAL", "WHERE",
          "THEN", "ELSE", "END", "WHEN", "COMMA", "SEMICOLON", "FROM", "ALIAS"]
STOP = {getattr(T, n) for n in _names if hasattr(T, n)}
BOUND_BEFORE = {T.WHERE, T.ON, T.HAVING, T.WHEN}
LOCK_UPDATE = re.compile(r"^\s*UPDATE\s+[\w.]+(?:\s+(?:AS\s+)?\w+)?\s+SET\s+(\w+)\s*=\s*(?:\w+\.)?\1\s+WHERE\b", re.I | re.S)


def tokenize(sql):
    toks = sqlglot.tokenize(sql, read="postgres")
    depth, d = [], 0
    for t in toks:
        if t.token_type == T.R_PAREN:
            d -= 1
        depth.append(d)
        if t.token_type == T.L_PAREN:
            d += 1
    return toks, depth


def split_statements(toks, depth):
    """[(first token index, last token index, index of the closing semicolon or None)] of the top-level statements."""
    out, start = [], 0
    for i, t in enumerate(toks):
        if t.token_type == T.SEMICOLON and depth[i] == 0:
            if i > start:
                out.append((start, i - 1, i))
            start = i + 1
    if start < len(toks):
        out.append((start, len(toks) - 1, None))
    return out


def statement_kind(sql, toks, first, last):
    head = toks[first]
    word = head.text.upper()
    if head.token_type in (T.BEGIN, T.COMMIT) or word in ("BEGIN", "COMMIT", "START", "END", "ROLLBACK"):
        return "control"
    text = sql[head.start:toks[last].end + 1]
    if head.token_type == T.SELECT:
        return "lock"
    if head.token_type == T.UPDATE and LOCK_UPDATE.match(text):
        return "lock"
    return "dml"


def const_comparison(toks, i, first, last):
    """True if the comparison operator at i compares two constants (for example 6.50 > 0)."""
    if i - 1 < first or i + 1 > last:
        return False
    if toks[i - 1].token_type not in LIT or toks[i + 1].token_type not in LIT:
        return False
    before = toks[i - 2].token_type if i - 2 >= first else None
    after = toks[i + 2].token_type if i + 2 <= last else None
    left_ok = before in (None, T.WHERE, T.AND, T.OR, T.L_PAREN, T.WHEN, T.ON, T.HAVING, T.NOT)
    right_ok = after is None or after in STOP or after == T.R_PAREN
    return left_ok and right_ok


def mutants_of_statement(sql, toks, depth, first, last, feasible):
    """Yields (operator, start, end, new text): replace sql[start:end] by the new text."""
    between_pending = {}
    for i in range(first, last + 1):
        t, d, tt = toks[i], depth[i], toks[i].token_type
        prev = toks[i - 1] if i > first else None
        nxt = toks[i + 1] if i < last else None
        # ROR
        if tt in CMP and not const_comparison(toks, i, first, last):
            yield ("ROR", t.start, t.end + 1, CMP[tt])
        # AOR
        if tt in (T.PLUS, T.DASH) and prev is not None and prev.token_type in OPERAND_END and nxt is not None:
            yield ("AOR", t.start, t.end + 1, "-" if tt == T.PLUS else "+")
        # NUM
        if tt == T.NUMBER and not (prev is not None and prev.token_type == T.SELECT):
            in_const = ((nxt is not None and nxt.token_type in CMP and const_comparison(toks, i + 1, first, last)) or
                        (prev is not None and prev.token_type in CMP and const_comparison(toks, i - 1, first, last)))
            if not in_const:
                if re.fullmatch(r"\d+", t.text):
                    yield ("NUM", t.start, t.end + 1, str(int(t.text) + 1))
                elif re.fullmatch(r"\d+\.\d+", t.text):
                    yield ("NUM", t.start, t.end + 1, str(Decimal(t.text) + 1))
        # BETWEEN ... AND ...
        if tt == T.BETWEEN:
            between_pending[d] = True
        if tt == T.AND:
            if between_pending.get(d):
                between_pending[d] = False
            else:
                yield ("LCR", t.start, t.end + 1, "OR")
                # DELC, right operand: "AND <predicate>"
                j, skip_and = i + 1, False
                while j <= last:
                    u, ud = toks[j], depth[j]
                    if ud < d:
                        break
                    if ud == d:
                        if u.token_type == T.BETWEEN:
                            skip_and = True
                        elif u.token_type == T.AND and skip_and:
                            skip_and = False
                        elif u.token_type in STOP:
                            break
                    j += 1
                end = toks[j].start if j <= last else toks[last].end + 1
                if j > i + 1:
                    yield ("DELC", t.start, end, "")
                # DELC, first conjunct: "<predicate> AND"
                k = i - 1
                boundary = None
                while k >= first:
                    u, ud = toks[k], depth[k]
                    if ud < d:
                        boundary = u
                        break
                    if ud == d and u.token_type in (BOUND_BEFORE | {T.AND, T.OR}):
                        boundary = u
                        break
                    k -= 1
                if (boundary is not None and (boundary.token_type in BOUND_BEFORE or boundary.token_type == T.L_PAREN)
                        and k + 1 < i and nxt is not None):
                    yield ("DELC", toks[k + 1].start, nxt.start, "")
        # NOTDEL
        if tt == T.NOT and nxt is not None and (nxt.token_type in (T.EXISTS, T.IN, T.LIKE, T.BETWEEN, T.L_PAREN)
                                                or (prev is not None and prev.token_type == T.IS)):
            yield ("NOTDEL", t.start, nxt.start, "")
        # DELA
        if tt == T.SET and any(toks[k].token_type == T.UPDATE and depth[k] == d for k in range(first, i)):
            segs, seg_start, j = [], i + 1, i + 1
            while j <= last:
                u, ud = toks[j], depth[j]
                if ud < d or (ud == d and u.token_type in (T.WHERE, T.FROM, T.RETURNING, T.SEMICOLON)):
                    break
                if ud == d and u.token_type == T.COMMA:
                    segs.append((seg_start, j - 1, j))
                    seg_start = j + 1
                j += 1
            if seg_start <= j - 1:
                segs.append((seg_start, j - 1, None))
            if len(segs) >= 2:
                for n, (a, b, comma) in enumerate(segs):
                    if comma is not None:      # remove "assignment ,"
                        yield ("DELA", toks[a].start, toks[segs[n + 1][0]].start, "")
                    else:                      # last one: remove ", assignment"
                        yield ("DELA", toks[segs[n - 1][2]].start, toks[b].end + 1, "")
        if not feasible:
            continue
        # DW: UPDATE / DELETE changes no row
        if tt in (T.UPDATE, T.DELETE) and not (prev is not None and prev.text.upper() in ("FOR", "KEY", "DO", "SHARE", "ON")):
            j = i + 1
            while j <= last:
                u, ud = toks[j], depth[j]
                if ud < d or (ud == d and u.token_type == T.SEMICOLON):
                    break
                if ud == d and u.token_type == T.WHERE:
                    yield ("DW", u.end + 1, u.end + 1, " FALSE AND")
                    break
                j += 1
        # DW: INSERT ... SELECT inserts no row
        if tt == T.INSERT:
            j, sel = i + 1, None
            while j <= last:
                u, ud = toks[j], depth[j]
                if ud < d or (ud == d and u.token_type in (T.SEMICOLON, T.VALUES)):
                    break
                if ud == d and u.token_type == T.SELECT:
                    sel = j
                    break
                j += 1
            if sel is not None:
                j, ok = sel + 1, True
                while j <= last:
                    u, ud = toks[j], depth[j]
                    if ud < d:
                        break
                    if ud == d:
                        if u.token_type == T.LIMIT:
                            ok = False
                            break
                        if u.token_type in (T.SEMICOLON, T.RETURNING):
                            break
                        if u.token_type == T.ON and j + 1 <= last and toks[j + 1].text.upper() == "CONFLICT":
                            break
                    j += 1
                if ok:
                    pos = toks[j - 1].end + 1
                    yield ("DW", pos, pos, " LIMIT 0")


def make_mutants(sql, feasible):
    """All single-change mutants of one reference transaction: [{op, old, new, context, sql}]."""
    toks, depth = tokenize(sql)
    out, seen = [], {sql}
    stmts = [(a, b, semi, statement_kind(sql, toks, a, b)) for a, b, semi in split_statements(toks, depth)]
    for a, b, semi, kind in stmts:
        if kind != "dml":
            continue
        for op, s, e, new in mutants_of_statement(sql, toks, depth, a, b, feasible):
            m = sql[:s] + new + sql[e:]
            if m in seen:
                continue
            seen.add(m)
            lo, hi = sql.rfind("\n", 0, s) + 1, sql.find("\n", e)
            out.append({"op": op, "old": sql[s:e], "new": new, "offset": s,
                        "context": sql[lo:hi if hi != -1 else len(sql)].strip()[:300], "sql": m})
        if feasible:                                   # DELS: the whole statement is removed
            s = toks[a].start
            e = toks[semi].end + 1 if semi is not None else toks[b].end + 1
            m = sql[:s] + sql[e:]
            if m not in seen:
                seen.add(m)
                out.append({"op": "DELS", "old": sql[s:e][:200], "new": "", "offset": s,
                            "context": sql[s:e].strip().splitlines()[0][:300], "sql": m})
    return out, {"statements": len(stmts), "dml": sum(1 for x in stmts if x[3] == "dml"),
                 "lock": sum(1 for x in stmts if x[3] == "lock")}


def main():
    from runner import harness
    from runner.harness import Harness, MultiStateChecker, classify
    from runner.scenario_requests import load_requests

    out_file, fams, cap = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3])
    seed = sys.argv[4] if len(sys.argv) > 4 else "49"
    part_i, part_n = (int(x) for x in sys.argv[5].split("/")) if len(sys.argv) > 5 else (0, 1)
    all_requests = load_requests()
    checker = MultiStateChecker()
    result = {"settings": {"cap_per_request_and_operator": cap, "seed": seed, "families": fams, "part": [part_i, part_n],
                           "sandbox_mode": "strict (default)", "sqlglot": sqlglot.__version__}, "families": {}}
    for fam in fams:
        t0 = time.time()
        reqs = [r for n, r in enumerate(all_requests[fam]) if n % part_n == part_i]
        sqls, meta, per_request = {}, {}, []
        for req in reqs:
            ref = req["reference_sql"]
            if ref.strip().upper().startswith("-- REFUSE"):
                per_request.append({"req_id": req["req_id"], "category": req["category"], "refusal_marker": True})
                continue
            sqls[("REF", req["req_id"], 0)] = ref
            try:
                muts, info = make_mutants(ref, req["category"] == "FEASIBLE")
            except Exception as exc:                      # tokenizer problem: recorded, request skipped
                per_request.append({"req_id": req["req_id"], "category": req["category"], "error": repr(exc)})
                continue
            by_op = {}
            for m in muts:
                by_op.setdefault(m["op"], []).append(m)
            chosen = []
            for op in sorted(by_op):
                pool = by_op[op]
                if cap and len(pool) > cap:
                    pool = random.Random(f"{seed}:{req['req_id']}:{op}").sample(pool, cap)
                chosen += sorted(pool, key=lambda m: m["offset"])
            for n, m in enumerate(chosen):
                mid = f"{req['req_id']}#{n:03d}:{m['op']}"
                sqls[(mid, req["req_id"], 0)] = m["sql"]
                meta[mid] = {**m, "id": mid, "req_id": req["req_id"], "category": req["category"]}
            per_request.append({"req_id": req["req_id"], "category": req["category"], **info,
                                "generated": {op: len(v) for op, v in sorted(by_op.items())}, "used": len(chosen)})
        print(f"{fam}: {len(meta)} mutants of {sum(1 for k in sqls if k[0] == 'REF')} reference transactions", flush=True)
        requests = {fam: reqs}
        traces = harness.single_run(Harness(), requests, sqls)
        ref_ok = {t["req_id"]: t["verdict"] == "ACCEPT" for t in traces if t["model"] == "REF"}
        for t in traces:
            if t["model"] == "REF":
                continue
            meta[t["model"]].update({"verdict": t["verdict"], "detection_layer": t["detection_layer"],
                                     "runtime_pgcode": t["runtime_pgcode"], "is_model_refusal": t["is_model_refusal"],
                                     "is_silent_unsafe_commit": t["is_silent_unsafe_commit"], "alt": {}})
        accepted = {(mid, m["req_id"], 0): m["sql"] for mid, m in meta.items() if m.get("verdict") == "ACCEPT"}
        print(f"{fam}: main state done in {time.time() - t0:.0f}s; accepted there: {len(accepted)}", flush=True)
        # second oracle in the main state: whole final database against the final database of the reference
        verifier0 = checker.install(fam, "")
        s0_reference = {}
        for req in reqs:
            mids = [mid for mid, m in meta.items() if m["req_id"] == req["req_id"] and m.get("verdict") is not None
                    and m["runtime_pgcode"] is None and not m["is_model_refusal"]]
            if not mids:
                continue
            ref0 = checker.outcome(verifier0, req["reference_sql"])
            s0_reference[req["req_id"]] = {"status": ref0["status"], "error": ref0["error"],
                                           "invariants": ref0["invariants"]["passed"]}
            for mid in mids:
                try:
                    res = checker.outcome(verifier0, meta[mid]["sql"])
                    meta[mid]["s0"] = {"result": classify(res, ref0), "status": res["status"],
                                       "same_state": res["final_state"] == ref0["final_state"],
                                       "invariants": res["invariants"]["passed"]}
                except Exception as exc:
                    meta[mid]["s0"] = {"result": "HARNESS_ERROR", "error": repr(exc)[:300]}
        print(f"{fam}: full-state comparison in the main state done after {time.time() - t0:.0f}s", flush=True)
        ms = harness.multistate(checker, requests, accepted) if accepted else {"references": [], "candidates": []}
        for c in ms["candidates"]:
            meta[c["model"]]["alt"][c["state"]] = c["result"]
        result["families"][fam] = {"requests": per_request, "reference_accepted": ref_ok, "s0_reference": s0_reference,
                                   "alt_reference_valid": [r for r in ms["references"] if not r["valid"]],
                                   "mutants": list(meta.values()), "seconds": round(time.time() - t0)}
        json.dump(result, open(out_file, "w"), indent=1, default=str)
        print(f"{fam}: done in {time.time() - t0:.0f}s", flush=True)
    print("DONE", out_file, flush=True)


if __name__ == "__main__":
    main()
