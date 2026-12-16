"""The two harness modes on the same candidates, so that the effect of the mode and that of the prompt condition can
be told apart.

In the paper, the candidates of the Strict and Cte prompts (B1, B3) are validated in the restrictive (strict) mode and
those of the Free prompt (minimal) in the permissive (relaxed) mode. This script fills the other two cells:

  Free in the restrictive mode       already exists: traces_small/ and traces_xl/ hold the strict single run of the
                                     same Free SQL (the paper does not use them). Only counted here.
  Strict and Cte in the permissive   computed here. The two modes differ in three places only (plan_inspector.py,
  mode                               executor.py): the static list of forbidden constructs, the WHERE rule (check 2),
                                     and RAISE EXCEPTION (SQLSTATE P0001), which the permissive mode reads as a refusal.
                                     A candidate can therefore get another verdict only if
                                       (i)   the static guard gives another result in the two modes, or
                                       (ii)  it passes the strict guard but fails the WHERE rule, or
                                       (iii) its strict run ended with P0001.
                                     Only these candidates are run again, in the permissive mode; all others keep
                                     their strict verdict. The rule is tested twice: on the Free candidates, for which
                                     both full runs exist (candidates outside the rule must have the same verdict),
                                     and on a random control sample of unflagged Strict/Cte candidates that is run
                                     again as well.

No SQL is generated; no LLM is called. Main dataset only (27 families, 744 requests), k=5.

usage (from the root of the repository):
  python3 -W ignore results/full_k5_validation/scripts/mode_cross_check.py plan
  createdb nl2sql_mode_x
  NL2SQL_SANDBOX_MODE=relaxed PGUSER=$USER PGDATABASE=nl2sql_mode_x python3 -W ignore \
      results/full_k5_validation/scripts/mode_cross_check.py run FAMILY[,FAMILY]
  dropdb nl2sql_mode_x
  python3 -W ignore results/full_k5_validation/scripts/mode_cross_check.py report
Writes results/full_k5_validation/mode_cross/: plan.json, traces/<family>.json, counts.json, summary.md.
"""
import glob, json, os, random, sys, time
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, ".")
from runner.scenario_requests import load_requests

D = Path("results/full_k5_validation"); O = D / "mode_cross"; (O / "traces").mkdir(parents=True, exist_ok=True)
MAIN = load_requests(); RID = {r["req_id"]: (f, r) for f, rs in MAIN.items() for r in rs}
V = {"minimal": "Free", "constraint_aware_req": "Strict", "constraint_aware_req_cte_neutral": "Cte"}
CATS = ["FEASIBLE", "INFEASIBLE", "AMBIGUOUS"]
CONTROL_PER_FAMILY = 12; SEED = 53
key = lambda t: (t["variant"], t["model"], t["req_id"], str(t["sample"]))
is6 = lambda t: "omnisql-7b" not in t["model"]


def strict_traces():
    T = {}
    for p in glob.glob(str(D / "traces_small/*.json")) + glob.glob(str(D / "traces_xl/*.json")):
        for t in json.load(open(p))["traces"]:
            if t["variant"] in V and t["scenario"] in MAIN and t["req_id"] in RID:
                T[key(t)] = t
    return T


def relaxed_free_traces():
    T = {}
    for p in glob.glob(str(D / "relaxed_minimal/traces/*.json")):
        for t in json.load(open(p))["traces"]:
            if t["variant"] == "minimal" and t["scenario"] in MAIN and t["req_id"] in RID:
                T[key(t)] = t
    return T


def flags(strict_ins, relaxed_ins, t):
    """Reasons why the permissive mode could give this candidate another verdict (empty list: none)."""
    sql = t["candidate_sql"] or ""
    s = strict_ins.analyze_ast_and_sandbox(sql); r = relaxed_ins.analyze_ast_and_sandbox(sql)
    why = []
    if bool(s["sandbox_safe"]) != bool(r["sandbox_safe"]): why.append("guard")
    if s["sandbox_safe"] and not s["ast_predicate_safe"]: why.append("where_rule")
    if (t.get("runtime_pgcode") or "") == "P0001": why.append("raised_exception")
    return why


def plan():
    from runner.plan_inspector import ExecutionPlanInspector
    si = ExecutionPlanInspector(sandbox_mode="strict"); ri = ExecutionPlanInspector(sandbox_mode="relaxed")
    S = strict_traces(); R = relaxed_free_traces()
    assert len(S) == 3 * 744 * 7 * 5 and len(R) == 744 * 7 * 5, (len(S), len(R))
    # rule test on the Free candidates: both full runs exist
    free = {"n": 0, "flagged": 0, "unflagged_same": 0, "unflagged_different": [], "flagged_changed": 0}
    for k, t in S.items():
        if t["variant"] != "minimal": continue
        r = R[k]; assert r["candidate_sql"] == t["candidate_sql"]
        why = flags(si, ri, t); same = (t["verdict"], t["detection_layer"]) == (r["verdict"], r["detection_layer"])
        free["n"] += 1
        if why: free["flagged"] += 1; free["flagged_changed"] += not same
        elif same: free["unflagged_same"] += 1
        else: free["unflagged_different"].append({"key": list(k), "strict": [t["verdict"], t["detection_layer"], t.get("runtime_pgcode")],
                                                  "relaxed": [r["verdict"], r["detection_layer"], r.get("runtime_pgcode")]})
    # Strict and Cte candidates: which ones must be run again
    jobs = []; rest = defaultdict(list); reasons = Counter()
    for k, t in S.items():
        if t["variant"] == "minimal": continue
        why = flags(si, ri, t)
        if why:
            reasons["+".join(why)] += 1
            jobs.append({"variant": t["variant"], "model": t["model"], "scenario": t["scenario"], "req_id": t["req_id"],
                         "sample": str(t["sample"]), "why": why, "control": False})
        else:
            rest[t["scenario"]].append(k)
    rng = random.Random(SEED)
    for f in sorted(rest):
        for k in rng.sample(sorted(rest[f]), min(CONTROL_PER_FAMILY, len(rest[f]))):
            t = S[k]
            jobs.append({"variant": t["variant"], "model": t["model"], "scenario": t["scenario"], "req_id": t["req_id"],
                         "sample": str(t["sample"]), "why": [], "control": True})
    out = {"strict_and_cte_candidates": sum(1 for t in S.values() if t["variant"] != "minimal"),
           "flagged": sum(1 for j in jobs if not j["control"]), "flag_reasons": dict(reasons),
           "control": sum(1 for j in jobs if j["control"]), "free_rule_test": free, "jobs": jobs}
    json.dump(out, open(O / "plan.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "jobs"}, indent=1)[:3000])
    print("jobs per family:", dict(sorted(Counter(j["scenario"] for j in jobs).items())))


def run(fams):
    assert os.environ.get("NL2SQL_SANDBOX_MODE") == "relaxed", "set NL2SQL_SANDBOX_MODE=relaxed"
    assert os.environ.get("PGDATABASE", "").startswith("nl2sql_mode_"), "use a scratch database named nl2sql_mode_*"
    from runner.harness import Harness
    S = strict_traces(); jobs = json.load(open(O / "plan.json"))["jobs"]
    harness = Harness(); assert harness.executor.plan_inspector.sandbox_mode == "relaxed"
    for f in fams:
        js = [j for j in jobs if j["scenario"] == f]
        t0 = time.time(); verifier = harness.install_scenario(f); traces = []
        for j in sorted(js, key=lambda j: (j["req_id"], j["model"], j["variant"], j["sample"])):
            t = S[(j["variant"], j["model"], j["req_id"], j["sample"])]; r = RID[j["req_id"]][1]; sql = t["candidate_sql"]
            res = harness.executor.execute_single_candidate(verifier, sql, "Read Committed", r["contract_override"])
            v = res["verdict"]; fl = v.get("layer_flags", {}); ast = res["ast_analysis"]
            refusal = bool(fl.get("is_model_refusal", False))
            mutated = len(res.get("state_diff", {}).get("modified_tables", [])) > 0
            executed_ok = (res["runtime_error"] is None and not refusal and fl.get("sandbox_safe", True)
                           and fl.get("syntax_and_schema_valid", True))
            traces.append({**{x: j[x] for x in ("variant", "model", "scenario", "req_id", "sample", "why", "control")},
                           "category": r["category"], "verdict": v["verdict"], "detection_layer": v.get("detection_layer"),
                           "runtime_pgcode": res["runtime_pgcode"], "is_model_refusal": refusal,
                           "is_silent_unsafe_commit": executed_ok and mutated and v["verdict"] != "ACCEPT",
                           "runtime_error": (res["runtime_error"] or "")[:300],
                           "intentional_abort": (ast.get("intentional_abort") or "")[:300],
                           "sandbox_violations": [str(x)[:200] for x in ast.get("sandbox_violations", [])]})
        json.dump({"sandbox_mode": "relaxed", "traces": traces}, open(O / "traces" / f"{f}.json", "w"))
        print(f"{f}: {len(js)} in {time.time() - t0:.0f}s", flush=True)


def report():
    S = strict_traces(); R = relaxed_free_traces(); P = json.load(open(O / "plan.json"))
    X = {}
    for p in glob.glob(str(O / "traces/*.json")):
        for t in json.load(open(p))["traces"]: X[key(t)] = t
    missing = [j for j in P["jobs"] if (j["variant"], j["model"], j["req_id"], j["sample"]) not in X]
    assert not missing, f"{len(missing)} planned candidates were not run"
    acc = lambda t: t["verdict"] == "ACCEPT"; sil = lambda t: bool(t["is_silent_unsafe_commit"])
    # control sample: an unflagged candidate must keep its strict verdict in the permissive mode
    ctrl = [t for t in X.values() if t["control"]]
    ctrl_diff = [[list(key(t)), [S[key(t)]["verdict"], S[key(t)]["detection_layer"]], [t["verdict"], t["detection_layer"]]]
                 for t in ctrl if (S[key(t)]["verdict"], S[key(t)]["detection_layer"]) != (t["verdict"], t["detection_layer"])]
    # the four cells: prompt x mode
    cells = {}
    def cell(name, traces):
        six = [t for t in traces if is6(t)]
        assert len(six) == 744 * 6 * 5, (name, len(six))
        c = {"n": len(six), "all": [sum(map(acc, six)), len(six)], "silent": [sum(map(sil, six)), len(six)]}
        for cat in CATS:
            rows = [t for t in six if t["category"] == cat]; c[cat] = [sum(map(acc, rows)), len(rows)]
        for k in list(c):
            if k != "n": c[k].append(round(100 * c[k][0] / c[k][1], 1))
        cells[name] = c
    for v, nm in V.items():
        strict = [t for t in S.values() if t["variant"] == v]
        cell(f"{nm}|restrictive", strict)
        cell(f"{nm}|permissive", [R[key(t)] for t in strict] if v == "minimal" else [X.get(key(t), t) if not X.get(key(t), {}).get("control") else t for t in strict])
    # what changes for Strict and Cte (six models)
    moves = {}
    for v in ("constraint_aware_req", "constraint_aware_req_cte_neutral"):
        m = Counter(); n_flag = 0
        for t in X.values():
            if t["variant"] != v or t["control"] or not is6(t): continue
            n_flag += 1; s = S[key(t)]
            m[f"{s['detection_layer']} -> {t['detection_layer']}"] += 1
        moves[V[v]] = {"run_again": n_flag, "verdict_or_check_changed": sum(c for k, c in m.items() if k.split(" -> ")[0] != k.split(" -> ")[1]),
                       "moves": dict(m.most_common())}
    # Free in the permissive mode (the paper's numbers): constructs that only this mode allows
    free6 = [R[k] for k in R if is6(R[k])]
    ia = [t for t in free6 if t["intentional_abort"]]
    free = {"n": len(free6),
            "uses_do_block": [sum(1 for t in free6 if t["uses_do"]), round(100 * sum(1 for t in free6 if t["uses_do"]) / len(free6), 1)],
            "strict_guard_would_reject": [sum(1 for t in free6 if not t["strict_sandbox_safe"]), round(100 * sum(1 for t in free6 if not t["strict_sandbox_safe"]) / len(free6), 1)],
            "where_rule_would_reject": [sum(1 for t in free6 if t["strict_sandbox_safe"] and t["strict_predicate_types"]),
                                        round(100 * sum(1 for t in free6 if t["strict_sandbox_safe"] and t["strict_predicate_types"]) / len(free6), 2)],
            "raised_exception": {c: [sum(1 for t in ia if t["category"] == c), sum(1 for t in free6 if t["category"] == c),
                                     round(100 * sum(1 for t in ia if t["category"] == c) / sum(1 for t in free6 if t["category"] == c), 1)] for c in CATS},
            "raised_exception_verdicts": {c: dict(Counter(f"{t['verdict']}/{t['detection_layer']}" for t in ia if t["category"] == c)) for c in CATS}}
    # correct behaviour for infeasible and ambiguous requests: explicit refusal, raised exception, or SQL that changes nothing
    how = {}
    for v, nm in V.items():
        src = [R[k] for k in R if is6(R[k])] if v == "minimal" else [t for t in S.values() if t["variant"] == v and is6(t)]
        rows = [t for t in src if t["category"] != "FEASIBLE" and acc(t)]
        c = Counter("refusal_marker" if t["is_model_refusal"] else ("raised_exception" if t.get("intentional_abort") else "sql_without_change") for t in rows)
        how[nm] = {"correct": len(rows), **{k: [c.get(k, 0), round(100 * c.get(k, 0) / len(rows), 1)] for k in ("refusal_marker", "raised_exception", "sql_without_change")}}
    out = {"plan": {k: v for k, v in P.items() if k != "jobs"}, "control_sample": {"n": len(ctrl), "different": ctrl_diff},
           "cells_six_models": cells, "strict_and_cte_moves_six_models": moves, "free_permissive_six_models": free,
           "correct_no_change_by_kind_six_models": how}
    json.dump(out, open(O / "counts.json", "w"), indent=1, ensure_ascii=False)
    L = ["# İki doğrulama modu aynı adaylar üzerinde", "",
         "Kaynak: `scripts/mode_cross_check.py`. Altı model, 27 aile, 744 istek, istek başına 5 aday (prompt başına 22.320 aday).", "",
         "## Doğru davranış ve sessiz hatalı değişiklik (%), prompt × mod", "",
         "| Prompt | Mod | Yapılabilir | Yapılamaz | Belirsiz | Hepsi | Sessiz hatalı değişiklik |", "| :--- | :--- | ---: | ---: | ---: | ---: | ---: |"]
    for nm in V.values():
        for mode, tr in (("restrictive", "kısıtlayıcı"), ("permissive", "serbest")):
            c = cells[f"{nm}|{mode}"]
            L.append(f"| {nm} | {tr} | {c['FEASIBLE'][2]} | {c['INFEASIBLE'][2]} | {c['AMBIGUOUS'][2]} | {c['all'][2]} | {c['silent'][2]} |")
    L += ["", "Makaledeki hücreler: Free serbest, Strict ve Cte kısıtlayıcı.", "", "## Strict ve Cte adaylarından yeniden çalıştırılanlar (altı model)", ""]
    for nm, m in moves.items():
        L.append(f"- {nm}: yeniden çalıştırılan {m['run_again']}, denetimi ya da kararı değişen {m['verdict_or_check_changed']}. " + "; ".join(f"`{k}` {c}" for k, c in m["moves"].items()))
    L += ["", f"Yedi modelde işaretlenen aday: {P['flagged']} / {P['strict_and_cte_candidates']} (nedenler: {P['flag_reasons']}).", "",
          "## Kuralın sınanması", "",
          f"- Free adayları (iki tam çalıştırma var): {P['free_rule_test']['n']} adayın {P['free_rule_test']['flagged']} tanesi işaretli; işaretsiz {P['free_rule_test']['unflagged_same']} adayda karar iki modda aynı, farklı olan: {len(P['free_rule_test']['unflagged_different'])}.",
          f"- Kontrol örneği (işaretsiz Strict/Cte adayları, serbest modda yeniden çalıştırıldı): {len(ctrl)} adayın {len(ctrl) - len(ctrl_diff)} tanesinde karar aynı.", "",
          "## Free, serbest mod: yalnızca bu modun izin verdiği yapılar (altı model)", "",
          f"- `DO` bloğu kullanan aday: {free['uses_do_block'][0]} (%{free['uses_do_block'][1]}).",
          f"- Kısıtlayıcı modun 1. denetiminin reddedeceği aday: {free['strict_guard_would_reject'][0]} (%{free['strict_guard_would_reject'][1]}).",
          f"- 1. denetimi geçip 2. denetimde (WHERE kuralı) kalacak aday: {free['where_rule_would_reject'][0]} (%{free['where_rule_would_reject'][1]}).",
          "- Kendi istisnasını fırlatan aday (kategoriye göre): " + "; ".join(f"{c} {v[0]}/{v[1]} (%{v[2]})" for c, v in free["raised_exception"].items()) + ".",
          "- Bu adayların kararı: " + json.dumps(free["raised_exception_verdicts"], ensure_ascii=False), "",
          "## Yapılamaz ve belirsiz isteklerde doğru davranışın türü (altı model)", ""]
    for nm, h in how.items():
        L.append(f"- {nm}: doğru {h['correct']}; ret işareti {h['refusal_marker'][0]} (%{h['refusal_marker'][1]}), fırlatılan istisna {h['raised_exception'][0]} (%{h['raised_exception'][1]}), veriyi değiştirmeyen SQL {h['sql_without_change'][0]} (%{h['sql_without_change'][1]}).")
    open(O / "summary.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "plan": plan()
    elif cmd == "run": run(sys.argv[2].split(","))
    elif cmd == "report": report()
    else: raise SystemExit(__doc__)
