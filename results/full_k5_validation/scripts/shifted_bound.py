"""
Why does the harness reject only 24.7% of the mutants with a shifted comparison bound (operator ROR)?

Read-only recount from the stored mutation traces (mutation/traces/*.json, written by mutation_test.py) and from the
scenario files (requests.json, schema.sql, states/). No database is used and nothing is executed.

A ROR mutant replaces one comparison operator of the reference transaction:  >= <-> >,  <= <-> <.  The mutant and
the reference can differ only in a state in which a row that reaches this comparison has both sides exactly equal.
This script splits the 530 ROR mutants of feasible requests by properties that can be read from the SQL text:

  direction   the reference operator includes equality (>=, <=; the mutant excludes it) or is strict (>, <)
  clause      the comparison is a row condition (WHERE / ON / HAVING) or a CASE branch (WHEN)
  operands    date or time values / a bare number that occurs in the request text / a bare number that does not
              (a constant of the rules) / no bare number (columns, expressions, aggregates on both sides)

and counts, per request and per family, how many are rejected in the initial state, only in an alternative state,
or in no tested state. What it cannot decide: whether a mutant that survives is equivalent in every possible
database state, and which alternative state was written for which rule threshold (the state files name their
purpose only in a comment).

usage (from the root of the repository):
  python3 -W ignore results/full_k5_validation/scripts/shifted_bound.py
writes results/full_k5_validation/bound_and_date_checks/shifted_bound.json and shifted_bound.md
"""
import glob, json, re, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path

import sqlglot
from sqlglot.tokens import TokenType as T

BASE = Path("results/full_k5_validation")
SCEN = Path("scenarios")
OUT = BASE / "bound_and_date_checks"

INCLUSIVE = {">=", "<="}
LEFT_STOP = {T.AND, T.OR, T.WHERE, T.WHEN, T.ON, T.HAVING, T.NOT, T.COMMA, T.THEN, T.ELSE, T.SELECT, T.SET,
             T.SEMICOLON}
RIGHT_STOP = {T.AND, T.OR, T.THEN, T.ELSE, T.END, T.COMMA, T.SEMICOLON, T.RETURNING, T.GROUP_BY, T.ORDER_BY,
              T.HAVING, T.LIMIT, T.FOR, T.UNION, T.WHERE, T.FROM}
CLAUSE = {T.WHEN: "case_branch", T.WHERE: "row_condition", T.ON: "row_condition", T.HAVING: "row_condition",
          T.SELECT: "other", T.SET: "other"}
NOW = re.compile(r"\b(now\s*\(|current_timestamp|current_date|clock_timestamp|localtimestamp|statement_timestamp"
                 r"|transaction_timestamp)", re.I)
TIME_WORD = re.compile(r"\binterval\b|'\d{4}-\d{2}-\d{2}", re.I)
TIME_TYPE = re.compile(r"^(date|time|timestamp|timestamptz)\b", re.I)
NUMBER = re.compile(r"\d+(?:\.\d+)?")


def pct(a, b):
    return round(100.0 * a / b, 1) if b else None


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


def time_columns(family):
    """Names of the columns of the family whose declared type is a date or time type."""
    text = (SCEN / family / "schema.sql").read_text(encoding="utf-8")
    cols = set()
    for body in re.findall(r"CREATE TABLE\s+\w+\s*\((.*?)\n\);", text, re.S | re.I):
        for line in body.splitlines():
            line = line.split("--")[0].strip().rstrip(",")
            m = re.match(r"(\w+)\s+(.+)", line)
            if not m or m.group(1).upper() in ("CONSTRAINT", "PRIMARY", "FOREIGN", "UNIQUE", "CHECK", "EXCLUDE"):
                continue
            if TIME_TYPE.match(m.group(2)):
                cols.add(m.group(1).lower())
    return cols


def norm_number(s):
    return s.rstrip("0").rstrip(".") if "." in s else s


def describe(ref_sql, offset, old, prompt, tcols):
    """Properties of the comparison whose operator starts at the given offset of the reference transaction."""
    toks, depth = tokenize(ref_sql)
    i = next((n for n, t in enumerate(toks) if t.start == offset), None)
    if i is None or toks[i].text != old:
        return None
    d = depth[i]
    a = i - 1
    while a >= 0 and depth[a] >= d and not (depth[a] == d and toks[a].token_type in LEFT_STOP):
        a -= 1
    b = i + 1
    while b < len(toks) and depth[b] >= d and not (depth[b] == d and toks[b].token_type in RIGHT_STOP):
        b += 1
    left, right = toks[a + 1:i], toks[i + 1:b]
    if not left or not right:
        return None
    ltxt = ref_sql[left[0].start:left[-1].end + 1]
    rtxt = ref_sql[right[0].start:right[-1].end + 1]
    # enclosing clause: nearest keyword to the left that is not inside a deeper parenthesis
    clause, k, low = "other", i - 1, d
    while k >= 0:
        low = min(low, depth[k])
        if depth[k] <= low and toks[k].token_type in CLAUSE:
            clause = CLAUSE[toks[k].token_type]
            break
        if toks[k].token_type == T.SEMICOLON and depth[k] == 0:
            break
        k -= 1
    both = ltxt + " " + rtxt
    names = {t.text.lower() for t in left + right if t.token_type in (T.VAR, T.IDENTIFIER)}
    is_now = bool(NOW.search(both))
    is_time = is_now or bool(TIME_WORD.search(both)) or bool(names & tcols)
    bare = None
    for side in (left, right):
        if len(side) == 1 and side[0].token_type == T.NUMBER:
            bare = side[0].text
    if is_time:
        operands = "date_or_time"
    elif bare is not None:
        in_prompt = norm_number(bare) in {norm_number(x) for x in NUMBER.findall(prompt.replace(",", ""))}
        operands = "number_from_request" if in_prompt else "number_not_in_request"
    else:
        operands = "no_bare_number"
    return {"direction": "inclusive_to_strict" if old in INCLUSIVE else "strict_to_inclusive", "clause": clause,
            "operands": operands, "current_time": is_now, "left": ltxt, "right": rtxt}


GOOD = ("CORRECT", "AMBIGUOUS")


def ran_without_error(m):
    """Same rule as mutation_report.py: not stopped by a PostgreSQL error and not an empty transaction."""
    if m["verdict"] == "ACCEPT":
        return True
    if m["runtime_pgcode"] is not None:
        return False
    return not (m["detection_layer"] == "SYNTAX_OR_SCHEMA_VERIFICATION" or m["is_model_refusal"])


def fate(m):
    """Same rule as mutation_report.py (all ROR mutants of feasible requests ran without an error)."""
    if m["verdict"] != "ACCEPT":
        return "initial"
    if any(v not in GOOD for v in m["alt"].values()):
        return "alternative"
    return "survived"


def table(rows):
    """{key: Counter(fate)} -> {key: {...counts, rejected, share}}"""
    out = {}
    for key in sorted(rows):
        c = rows[key]
        n = sum(c.values())
        rej = c["initial"] + c["alternative"]
        out[key] = {"mutants": n, "rejected_initial_state": c["initial"],
                    "rejected_only_alternative_state": c["alternative"], "survived": c["survived"],
                    "rejected": rej, "rejected_pct": pct(rej, n)}
    return out


def main():
    requests, tcols, n_states = {}, {}, {}
    for f in sorted(SCEN.glob("*/requests.json")):
        fam = f.parent.name
        for r in json.loads(f.read_text(encoding="utf-8")):
            requests[(fam, r["req_id"])] = r
        tcols[fam] = time_columns(fam)
        n_states[fam] = len(list((f.parent / "states").glob("*.sql")))

    ror, generated, feasible_ran = [], Counter(), 0
    for f in sorted(glob.glob(str(BASE / "mutation/traces/*.json"))):
        data = json.load(open(f))
        for fam, d in data["families"].items():
            for pr in d["requests"]:
                if pr.get("category") == "FEASIBLE" and "generated" in pr:
                    generated[(fam, pr["req_id"])] = pr["generated"].get("ROR", 0)
            for m in d["mutants"]:
                if m["category"] != "FEASIBLE":
                    continue
                if ran_without_error(m):
                    feasible_ran += 1
                if m["op"] == "ROR":
                    ror.append({**m, "family": fam})

    unparsed, mismatch = 0, 0
    for m in ror:
        ref = m["sql"][:m["offset"]] + m["old"] + m["sql"][m["offset"] + len(m["new"]):]
        req = requests[(m["family"], m["req_id"])]
        if ref != req["reference_sql"]:
            mismatch += 1
        m["fate"] = fate(m)
        m["d"] = describe(ref, m["offset"], m["old"], req["prompt"], tcols[m["family"]])
        if m["d"] is None:
            unparsed += 1
            m["d"] = {"direction": "inclusive_to_strict" if m["old"] in INCLUSIVE else "strict_to_inclusive",
                      "clause": "other", "operands": "unparsed", "current_time": False}

    total = Counter(m["fate"] for m in ror)
    n = len(ror)
    rejected = total["initial"] + total["alternative"]

    by = {k: defaultdict(Counter) for k in ("direction", "clause", "operands", "family", "old_new")}
    for m in ror:
        by["direction"][m["d"]["direction"]][m["fate"]] += 1
        by["clause"][m["d"]["clause"]][m["fate"]] += 1
        by["operands"][m["d"]["operands"]][m["fate"]] += 1
        by["family"][m["family"]][m["fate"]] += 1
        by["old_new"][f"{m['old']} -> {m['new']}"][m["fate"]] += 1

    # per request: how many comparisons with a bound does the reference have, how many were tested, how many rejected
    per_req = defaultdict(Counter)
    for m in ror:
        per_req[(m["family"], m["req_id"])][m["fate"]] += 1
    reqs_with = len(per_req)
    reqs_any_rejected = sum(1 for c in per_req.values() if c["initial"] + c["alternative"] > 0)
    reqs_all_rejected = sum(1 for c in per_req.values() if c["survived"] == 0)
    reqs_any_initial = sum(1 for c in per_req.values() if c["initial"] > 0)
    gen = [generated[k] for k in per_req]
    feasible_requests = sum(1 for r in requests.values() if r["category"] == "FEASIBLE")

    fam_rows = table(by["family"])
    rates = {f: r["rejected_pct"] for f, r in fam_rows.items()}
    accepted_initial = total["alternative"] + total["survived"]
    catching_states = Counter()
    for m in ror:
        if m["fate"] == "alternative":
            for s, v in m["alt"].items():
                if v not in GOOD:
                    catching_states[f"{m['family']}/{s}"] += 1
    alt_runs = sum(len(m["alt"]) for m in ror if m["fate"] != "initial")

    surv = [m for m in ror if m["fate"] == "survived"]
    surv_ops = Counter(m["d"]["operands"] for m in surv)
    surv_now = sum(1 for m in surv if m["d"]["current_time"])
    incl = table(by["direction"])["inclusive_to_strict"]

    result = {
        "source": "mutation/traces/*.json (operator ROR, feasible requests); scenarios/*/requests.json, schema.sql",
        "operator": "ROR: one comparison operator of the reference is replaced, >= <-> > and <= <-> <; "
                    "comparisons of two constants are not mutated; at most 3 per request (seed 49)",
        "checks": {"reference_rebuilt_from_mutant_differs_from_requests_json": mismatch,
                   "comparisons_not_parsed": unparsed},
        "ror_mutants": n,
        "ror_ran_without_error": sum(1 for m in ror if ran_without_error(m)),
        "ror_rejected": rejected,
        "ror_rejected_pct": pct(rejected, n),
        "ror_rejected_initial_state": total["initial"],
        "ror_rejected_initial_state_pct": pct(total["initial"], n),
        "ror_rejected_only_alternative_state": total["alternative"],
        "ror_rejected_only_alternative_state_pct": pct(total["alternative"], n),
        "ror_survived": total["survived"],
        "ror_survived_pct": pct(total["survived"], n),
        "feasible_mutants_ran_without_error": feasible_ran,
        "ror_accepted_initial_state": accepted_initial,
        "ror_alternative_state_catch_pct_of_accepted": pct(total["alternative"], accepted_initial),
        "ror_alternative_state_runs_of_accepted": alt_runs,
        "alternative_states_that_caught": dict(sorted(catching_states.items())),
        "by_operator_pair": table(by["old_new"]),
        "by_direction": table(by["direction"]),
        "by_clause": table(by["clause"]),
        "by_operands": table(by["operands"]),
        "survivors_by_operands": {k: [v, pct(v, len(surv))] for k, v in sorted(surv_ops.items())},
        "survivors_with_current_time": surv_now,
        "date_or_time_mutants": sum(by["operands"]["date_or_time"].values()),
        "date_or_time_rejected": by["operands"]["date_or_time"]["initial"] + by["operands"]["date_or_time"]["alternative"],
        "inclusive_comparisons": incl["mutants"],
        "inclusive_comparisons_row_on_bound_initial_state": incl["rejected_initial_state"],
        "inclusive_comparisons_row_on_bound_initial_state_pct": pct(incl["rejected_initial_state"], incl["mutants"]),
        "requests": {
            "feasible_requests": feasible_requests,
            "with_a_ror_mutant": reqs_with,
            "with_a_rejected_ror_mutant": reqs_any_rejected,
            "with_a_rejected_ror_mutant_pct": pct(reqs_any_rejected, reqs_with),
            "with_a_ror_mutant_rejected_in_initial_state": reqs_any_initial,
            "with_a_ror_mutant_rejected_in_initial_state_pct": pct(reqs_any_initial, reqs_with),
            "with_every_ror_mutant_rejected": reqs_all_rejected,
            "with_every_ror_mutant_rejected_pct": pct(reqs_all_rejected, reqs_with),
            "bound_comparisons_in_reference_total": sum(gen),
            "bound_comparisons_in_reference_median": statistics.median(gen),
            "bound_comparisons_in_reference_mean": round(statistics.mean(gen), 1),
            "bound_comparisons_in_reference_max": max(gen),
            "with_more_than_three_bound_comparisons": sum(1 for g in gen if g > 3),
        },
        "families": {
            "with_ror_mutants": len(fam_rows),
            "with_no_rejected_ror_mutant": sorted(f for f, r in rates.items() if r == 0.0),
            "min_rejected_pct": min(rates.values()),
            "max_rejected_pct": max(rates.values()),
            "alternative_states_per_family": dict(sorted(Counter(n_states[f] for f in fam_rows).items())),
            "by_family": {f: {**r, "alternative_states": n_states[f]} for f, r in fam_rows.items()},
        },
        "not_decided_mechanically": [
            "whether a surviving mutant is equivalent in every possible database state (for example a strict "
            "comparison of a column that a CHECK constraint keeps positive with 0) or a fault that no tested state "
            "exposes",
            "which alternative state was written for which rule threshold: the state files state their purpose "
            "only in a comment, so 'a state placed exactly on the threshold of this comparison' cannot be counted",
            "refusal guard versus data-modifying statement: the references are guarded statements (the condition "
            "is in the WHERE clause of the write or of a CTE that feeds it); the split by clause "
            "(row condition / CASE branch) is the nearest property that can be read from the text",
        ],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "shifted_bound.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    def rows(tab, labels=None):
        out = ["| | Mutants | Rejected, initial state | Rejected, only alternative state | Survived | Rejected |",
               "|---|---|---|---|---|---|"]
        for k, r in tab.items():
            out.append(f"| {(labels or {}).get(k, k)} | {r['mutants']} | {r['rejected_initial_state']} | "
                       f"{r['rejected_only_alternative_state']} | {r['survived']} | "
                       f"{r['rejected']}/{r['mutants']} ({r['rejected_pct']}%) |")
        return out

    q = result["requests"]
    fam = result["families"]
    md = [
        "# Shifted comparison bounds (operator ROR): why only 24.7% are rejected",
        "",
        "Recount from the stored mutation traces; no database run. Script: `scripts/shifted_bound.py`; "
        "numbers: `shifted_bound.json`.",
        "",
        f"- The operator replaces one comparison operator of a reference transaction (`>=` by `>`, `<=` by `<`, and "
        f"back). {n} such mutants of feasible requests were validated; all ran without an error. The harness "
        f"rejects {rejected} ({result['ror_rejected_pct']}%): {total['initial']} in the initial state and "
        f"{total['alternative']} only in an alternative state. {total['survived']} leave the same database as the "
        f"reference in every tested state.",
        "- Such a mutant differs from the reference only when a row that reaches the comparison has both sides "
        "exactly equal. A surviving mutant therefore means: in none of the tested states is a row of this request "
        "exactly on this bound (or the difference is hidden by another condition).",
        f"- Bounds per transaction: the {q['with_a_ror_mutant']} reference transactions with such a comparison "
        f"contain {q['bound_comparisons_in_reference_total']} of them (median {q['bound_comparisons_in_reference_median']}, "
        f"mean {q['bound_comparisons_in_reference_mean']}, largest {q['bound_comparisons_in_reference_max']}); "
        f"at most three per request were tested ({q['with_more_than_three_bound_comparisons']} requests have more).",
        f"- Initial state: {total['initial']} of the {n} mutated comparisons ({result['ror_rejected_initial_state_pct']}%) "
        f"are rejected there, in {q['with_a_ror_mutant_rejected_in_initial_state']} of {q['with_a_ror_mutant']} "
        f"requests ({q['with_a_ror_mutant_rejected_in_initial_state_pct']}%). Only for these does the initial state "
        f"hold a row exactly on the mutated bound whose outcome the operator decides. Of the "
        f"{result['inclusive_comparisons']} comparisons that include equality (`>=`, `<=`), "
        f"{result['inclusive_comparisons_row_on_bound_initial_state']} "
        f"({result['inclusive_comparisons_row_on_bound_initial_state_pct']}%) are rejected in the initial state.",
        f"- Per request: in {q['with_a_rejected_ror_mutant']} of {q['with_a_ror_mutant']} requests "
        f"({q['with_a_rejected_ror_mutant_pct']}%) at least one shifted bound is rejected in some state; in "
        f"{q['with_every_ror_mutant_rejected']} ({q['with_every_ror_mutant_rejected_pct']}%) every tested one.",
        f"- Alternative states: of the {accepted_initial} mutants accepted in the initial state, "
        f"{total['alternative']} ({result['ror_alternative_state_catch_pct_of_accepted']}%) are rejected in an "
        f"alternative state ({result['ror_rejected_only_alternative_state_pct']}% of the {n}). A family has 3 or 6 "
        f"alternative states for all its requests; {len(catching_states)} states in "
        f"{len({k.split('/')[0] for k in catching_states})} families reject at least one of these mutants.",
        f"- Date and time: {result['date_or_time_mutants']} mutated comparisons are between dates or times "
        f"({surv_now} use the current time); {result['date_or_time_rejected']} are rejected, so no tested state "
        f"holds a row exactly on such a bound.",
        "- Reading: the initial state places a row exactly on the bound for about a fifth of the mutated "
        "comparisons; for the others, no tested state holds such a row in a way that changes the outcome, so both "
        "operators give the same database there.",
        "",
        "## By direction of the change",
        "",
        *rows(result["by_direction"], {"inclusive_to_strict": "`>=` to `>`, `<=` to `<`",
                                       "strict_to_inclusive": "`>` to `>=`, `<` to `<=`"}),
        "",
        "## By clause",
        "",
        *rows(result["by_clause"], {"row_condition": "row condition (WHERE, ON, HAVING)",
                                    "case_branch": "CASE branch (WHEN)", "other": "other"}),
        "",
        "## By operands",
        "",
        *rows(result["by_operands"], {"date_or_time": "date or time values",
                                      "number_from_request": "a bare number that occurs in the request text",
                                      "number_not_in_request": "a bare number that does not (a constant of the rules)",
                                      "no_bare_number": "columns, expressions or aggregates on both sides"}),
        "",
        "## By family",
        "",
        f"{fam['with_ror_mutants']} families have such mutants; the rejected share lies between "
        f"{fam['min_rejected_pct']}% and {fam['max_rejected_pct']}%; families with none rejected: "
        f"{', '.join(fam['with_no_rejected_ror_mutant']) or 'none'}.",
        "",
        *rows(fam["by_family"]),
        "",
        "## Not decided by this recount",
        "",
        *[f"- {x[0].upper() + x[1:]}." for x in result["not_decided_mechanically"]],
        "",
    ]
    (OUT / "shifted_bound.md").write_text("\n".join(md), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if not isinstance(v, (dict, list))}, indent=1))
    print("by_direction", json.dumps(result["by_direction"]))
    print("by_clause", json.dumps(result["by_clause"]))
    print("by_operands", json.dumps(result["by_operands"]))
    print("requests", json.dumps(result["requests"]))
    print("families", json.dumps({k: v for k, v in result["families"].items() if k != "by_family"}))
    print("caught by", json.dumps(result["alternative_states_that_caught"]))
    print("survivors_by_operands", result["survivors_by_operands"])


if __name__ == "__main__":
    sys.exit(main())
