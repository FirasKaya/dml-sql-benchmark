"""D48: single-run counts for the DOLAP 2027 workshop paper (benchmark description + preliminary results).
Main dataset only: 27 families, 744 requests, k=5. No new SQL generation and no database run; cached traces are recounted.
Sources: B1 (constraint_aware_req) and B3 (constraint_aware_req_cte_neutral) from the strict traces
(traces_small/, traces_xl/); the unrestricted prompt (minimal) from the relaxed re-validation (relaxed_minimal/traces/, D43).
Main tables use 6 models (OmniSQL-7B writes almost no data-modifying SQL and is reported on its own line).
Intervals: percentile bootstrap, 2,000 resamples, whole scenario families resampled (27 clusters), fixed seed.
Writes paper_dolap/tables.json and paper_dolap/tables.md. Run from code/:
    python3.12 -W ignore results/full_k5_validation/scripts/paper_dolap_tables.py
"""
import glob, json, os, random, re, sys
from collections import Counter, defaultdict
sys.path.insert(0, ".")
from runner.scenario_requests import load_requests

D = "results/full_k5_validation"; O = f"{D}/paper_dolap"; os.makedirs(O, exist_ok=True)
MAIN = load_requests(); RID = {r["req_id"] for v in MAIN.values() for r in v}
V = {"minimal": "Kuralsız", "constraint_aware_req": "B1", "constraint_aware_req_cte_neutral": "B3"}
VO = ["minimal", "constraint_aware_req", "constraint_aware_req_cte_neutral"]
M = {"gpt-oss-20b-mxfp4": "gpt-oss-20b", "xiyansql-qwencoder-32b-2504": "XiYanSQL-QwenCoder-32B", "qwen2.5-coder-32b-instruct": "Qwen2.5-Coder-32B",
     "qwen3-coder-30b-a3b-instruct": "Qwen3-Coder-30B", "omnisql-32b": "OmniSQL-32B", "qwen2.5-coder-7b-instruct": "Qwen2.5-Coder-7B", "omnisql-7b": "OmniSQL-7B"}
sh = lambda m: M[m.split("/")[1].replace("-q8_0", "")]
CATS = ["FEASIBLE", "INFEASIBLE", "AMBIGUOUS"]
FENCE = "`" * 3
RUNTIME_GUARD = {"57014", "55P03", "42501"}   # timeout / lock timeout / permission, reported under the sandbox layer
SRC = {"benchmark": {"08", "12", "13", "27", "28"}, "anomaly_example": {"10", "14", "15", "16", "22", "24"}}
src = lambda f: next((k for k, v in SRC.items() if f[:2] in v), "designed")
size = lambda f: "large" if int(f[:2]) >= 22 else "small"

# ---- load: one trace per (variant, model, req_id, sample) ----
T = {}
dup = 0
for p in glob.glob(D + "/traces_small/*.json") + glob.glob(D + "/traces_xl/*.json"):
    for t in json.load(open(p))["traces"]:
        if t["variant"] == "minimal" or t["variant"] not in V or t["scenario"] not in MAIN or t["req_id"] not in RID: continue
        k = (t["variant"], t["model"], t["req_id"], t["sample"]); dup += k in T; T[k] = t
relaxed_modes = Counter()
for p in glob.glob(D + "/relaxed_minimal/traces/*.json"):
    d = json.load(open(p)); relaxed_modes[d.get("sandbox_mode")] += 1
    for t in d["traces"]:
        if t["variant"] != "minimal" or t["scenario"] not in MAIN or t["req_id"] not in RID: continue
        k = (t["variant"], t["model"], t["req_id"], t["sample"]); dup += k in T; T[k] = t
ALL = list(T.values())
six = [t for t in ALL if "omnisql-7b" not in t["model"]]
acc = lambda t: t["verdict"] == "ACCEPT"
check = {"traces_all_models": len(ALL), "traces_six_models": len(six), "duplicate_keys": dup,
         "per_variant_all": dict(Counter(V[t["variant"]] for t in ALL)), "per_variant_six": dict(Counter(V[t["variant"]] for t in six)),
         "families": len({t["scenario"] for t in ALL}), "requests": len({t["req_id"] for t in ALL}),
         "models": sorted({sh(t["model"]) for t in ALL}), "relaxed_file_modes": dict(relaxed_modes),
         "expected_per_variant_all": 744 * 5 * 7, "expected_per_variant_six": 744 * 5 * 6}

# ---- family-clustered bootstrap ----
FAMS = sorted(MAIN)
def boot(rows, num, den=lambda t: True, reps=2000, seed=20261202):
    """rows: traces; num/den: predicates. Returns [k, n, pct, lo, hi] with families resampled as clusters."""
    per = {f: [0, 0] for f in FAMS}
    for t in rows:
        if den(t): per[t["scenario"]][1] += 1; per[t["scenario"]][0] += bool(num(t))
    k = sum(v[0] for v in per.values()); n = sum(v[1] for v in per.values())
    if not n: return [0, 0, None, None, None]
    rng = random.Random(seed); vals = []
    for _ in range(reps):
        kk = nn = 0
        for f in rng.choices(FAMS, k=len(FAMS)): kk += per[f][0]; nn += per[f][1]
        if nn: vals.append(100 * kk / nn)
    vals.sort()
    return [k, n, round(100 * k / n, 1), round(vals[int(0.025 * len(vals))], 1), round(vals[int(0.975 * len(vals)) - 1], 1)]

out = {"check": check}

# ---- T1: correct behaviour by prompt x category (6 models) ----
out["by_prompt_category"] = {V[v]: {c: boot([t for t in six if t["variant"] == v and t["category"] == c], acc) for c in CATS} for v in VO}
out["by_prompt_all"] = {V[v]: boot([t for t in six if t["variant"] == v], acc) for v in VO}

# ---- T2: by model x prompt (7 models; no interval) ----
bm = defaultdict(lambda: defaultdict(lambda: [0, 0])); sm = defaultdict(lambda: [0, 0]); nodml = defaultdict(lambda: [0, 0])
DML = re.compile(r"\b(UPDATE|INSERT|DELETE|MERGE)\b", re.I)
for t in ALL:
    c = bm[(sh(t["model"]), V[t["variant"]])][t["category"]]; c[0] += acc(t); c[1] += 1
    s = sm[(sh(t["model"]), V[t["variant"]])]; s[0] += bool(t["is_silent_unsafe_commit"]); s[1] += 1
    d = nodml[sh(t["model"])]; d[0] += not DML.search(t["candidate_sql"] or ""); d[1] += 1
out["by_model_prompt"] = {f"{m}|{v}": {**{c: x[c] + [round(100 * x[c][0] / x[c][1], 1)] for c in CATS}, "silent": sm[(m, v)] + [round(100 * sm[(m, v)][0] / sm[(m, v)][1], 1)]}
                          for (m, v), x in sorted(bm.items())}
out["no_dml_share_by_model"] = {m: v + [round(100 * v[0] / v[1], 1)] for m, v in sorted(nodml.items())}

# ---- T3: where feasible requests fail (6 models), one group per sample ----
def group(t):
    if acc(t): return "accepted"
    if FENCE in (t["candidate_sql"] or ""): return "truncated_output"
    if t.get("is_model_refusal"): return "refused"
    # permissive mode only (D53): the candidate raised an exception itself; nothing changed. For a feasible request this
    # is a refusal of the candidate, so it is counted with the refusals and not with the contract failures.
    if t.get("intentional_abort"): return "raised_exception"
    L, c = t["detection_layer"], (t.get("runtime_pgcode") or "")
    if L == "STATIC_SANDBOX_GUARD": return "runtime_limit" if c in RUNTIME_GUARD else "forbidden_construct"
    if L == "STATIC_AST_PREDICATE": return "where_check"
    if L == "SYNTAX_OR_SCHEMA_VERIFICATION":
        return "unknown_object" if c in ("42703", "42P01", "42883") else ("syntax_error" if c == "42601" else "other_execution_error")
    if L == "NATIVE_DBMS_CONSTRAINT": return "schema_constraint"
    if L == "APPLICATION_INVARIANT": return "business_rule_check"
    if L == "STATE_EFFECT_CONTRACT": return "state_contract"
    return "other:" + str(L)
G = ["accepted", "unknown_object", "syntax_error", "other_execution_error", "forbidden_construct", "where_check", "runtime_limit",
     "schema_constraint", "business_rule_check", "state_contract", "refused", "raised_exception", "truncated_output"]
fd = {}
for c in CATS:
    fd[c] = {}
    for v in VO:
        rows = [t for t in six if t["variant"] == v and t["category"] == c]; cnt = Counter(group(t) for t in rows)
        fd[c][V[v]] = {"n": len(rows), **{g: [cnt.get(g, 0), round(100 * cnt.get(g, 0) / len(rows), 1)] for g in sorted(set(G) | set(cnt), key=lambda g: (G.index(g) if g in G else 99))}}
out["outcome_groups"] = fd
# merged view used in the paper (feasible): does not run / blocked by the harness rules / runs but wrong / refused or truncated
merge = {"does_not_run": ["unknown_object", "syntax_error", "other_execution_error"], "forbidden_or_limit": ["forbidden_construct", "where_check", "runtime_limit"],
         "schema_constraint": ["schema_constraint"], "business_rule_check": ["business_rule_check"], "state_contract": ["state_contract"],
         "refused_or_truncated": ["refused", "raised_exception", "truncated_output"]}
grp = {g: k for k, gs in merge.items() for g in gs}
out["feasible_merged"] = {V[v]: {k: boot([t for t in six if t["variant"] == v and t["category"] == "FEASIBLE"], lambda t, k=k: grp.get(group(t)) == k) for k in merge} for v in VO}

# ---- T4: silent incorrect commits (SQL ran without error, changed data, not accepted), 6 models ----
sil = lambda t: bool(t["is_silent_unsafe_commit"])
out["silent_by_prompt"] = {V[v]: {"all": boot([t for t in six if t["variant"] == v], sil), **{c: boot([t for t in six if t["variant"] == v and t["category"] == c], sil) for c in CATS}} for v in VO}
# among samples that executed and committed a change: how many were wrong?
out["silent_layers"] = {V[v]: dict(Counter(t["detection_layer"] for t in six if t["variant"] == v and sil(t))) for v in VO}

# ---- T5: request level (feasible): cells of 5 samples per (prompt, model, request) ----
cell = defaultdict(list)
for t in six:
    if t["category"] == "FEASIBLE": cell[(t["variant"], t["model"], t["req_id"])].append(acc(t))
rl = {}
for v in VO:
    cs = [x for (vv, m, r), x in cell.items() if vv == v]
    rl[V[v]] = {"cells": len(cs), "cell_sizes": dict(Counter(len(x) for x in cs)), "at_least_one": [sum(any(x) for x in cs), round(100 * sum(any(x) for x in cs) / len(cs), 1)],
                "all_five": [sum(all(x) for x in cs), round(100 * sum(all(x) for x in cs) / len(cs), 1)]}
    solved = {r for (vv, m, r), x in cell.items() if vv == v and any(x)}; rl[V[v]]["requests_solved_by_some_model"] = [len(solved), 453]
rl["any_prompt_requests_solved"] = [len({r for (vv, m, r), x in cell.items() if any(x)}), 453]
out["request_level_feasible"] = rl

# ---- T6: by risk pattern (feasible, 6 models; labels exist for families 10-29 only; a request can carry several) ----
pat = defaultdict(lambda: [0, 0]); patreq = defaultdict(set)
for t in six:
    if t["category"] != "FEASIBLE": continue
    for k in set(re.findall(r"K\d\d", str(t.get("patterns") or ""))):
        pat[(k, V[t["variant"]])][0] += acc(t); pat[(k, V[t["variant"]])][1] += 1; patreq[k].add(t["req_id"])
out["by_pattern_feasible"] = {k: {"requests": len(patreq[k]), **{V[v]: pat[(k, V[v])] + [round(100 * pat[(k, V[v])][0] / pat[(k, V[v])][1], 1)] for v in VO}} for k in sorted(patreq)}
out["pattern_labels_per_request"] = dict(Counter(len(set(re.findall(r"K\d\d", str(r.get("patterns") or "")))) for f in MAIN for r in MAIN[f] if int(f[:2]) >= 10))

# ---- T7: by family, source group and size (feasible, 6 models) ----
fam = defaultdict(lambda: [0, 0])
for t in six:
    if t["category"] == "FEASIBLE": fam[(t["scenario"], V[t["variant"]])][0] += acc(t); fam[(t["scenario"], V[t["variant"]])][1] += 1
out["by_family_feasible"] = {f: {V[v]: fam[(f, V[v])] + [round(100 * fam[(f, V[v])][0] / fam[(f, V[v])][1], 1)] for v in VO} for f in FAMS}
out["family_spread_feasible"] = {}
for v in VO:
    xs = sorted(out["by_family_feasible"][f][V[v]][2] for f in FAMS)
    out["family_spread_feasible"][V[v]] = {"min": xs[0], "q1": xs[len(xs) // 4], "median": xs[len(xs) // 2], "q3": xs[3 * len(xs) // 4], "max": xs[-1], "unweighted_mean": round(sum(xs) / len(xs), 1)}
out["by_source_feasible"] = {g: {V[v]: boot([t for t in six if t["variant"] == v and t["category"] == "FEASIBLE" and src(t["scenario"]) == g], acc)[:3] for v in VO} for g in ["benchmark", "anomaly_example", "designed"]}
out["by_size_feasible"] = {g: {V[v]: boot([t for t in six if t["variant"] == v and t["category"] == "FEASIBLE" and size(t["scenario"]) == g], acc)[:3] for v in VO} for g in ["small", "large"]}
# feasible requests by the number of tables in which the contract expects changed rows: 1, 2, 3 or more
REQ = {r["req_id"]: r for v in MAIN.values() for r in v}
ntab = lambda rid: sum(1 for x in REQ[rid]["contract"]["expected_affected_rows"].values() if x and x > 0)
tgrp = lambda rid: str(min(ntab(rid), 3))
out["by_tables_changed_feasible"] = {g: {"requests": sum(1 for r in REQ.values() if r["category"] == "FEASIBLE" and tgrp(r["req_id"]) == g),
                                         **{V[v]: boot([t for t in six if t["variant"] == v and t["category"] == "FEASIBLE" and tgrp(t["req_id"]) == g], acc)[:3] for v in VO}}
                                     for g in ["1", "2", "3"]}

# ---- T8: dataset description from the request files ----
ds = {"families": len(MAIN), "requests": sum(len(v) for v in MAIN.values()), "by_category": dict(Counter(r["category"] for v in MAIN.values() for r in v))}
for name, fn in (("by_source", src), ("by_size", size)):
    ds[name] = {}
    for f, rs in MAIN.items():
        g = ds[name].setdefault(fn(f), {"families": 0, "requests": 0, "FEASIBLE": 0, "INFEASIBLE": 0, "AMBIGUOUS": 0})
        g["families"] += 1; g["requests"] += len(rs)
        for r in rs: g[r["category"]] += 1
ds["requests_per_family"] = {f: len(rs) for f, rs in sorted(MAIN.items())}
ds["pattern_request_counts_all_categories"] = dict(sorted(Counter(k for f in MAIN for r in MAIN[f] for k in set(re.findall(r"K\d\d", str(r.get("patterns") or "")))).items()))
ds["nl_style"] = dict(Counter(str(r.get("nl_style")) for v in MAIN.values() for r in v))
stm = lambda s: len([x for x in re.split(r";\s*", re.sub(r"--[^\n]*", "", s or "")) if x.strip() and x.strip().upper() not in ("BEGIN", "COMMIT", "END", "START TRANSACTION")])
ref = [stm(r.get("reference_sql")) for v in MAIN.values() for r in v if r["category"] == "FEASIBLE" and r.get("reference_sql")]
ref.sort(); ds["reference_statements_feasible"] = {"n": len(ref), "median": ref[len(ref) // 2] if ref else None, "mean": round(sum(ref) / len(ref), 2) if ref else None, "max": ref[-1] if ref else None,
                                                    "share_multi_statement": round(100 * sum(x >= 2 for x in ref) / len(ref), 1) if ref else None}
nt = sorted(ntab(r["req_id"]) for v in MAIN.values() for r in v if r["category"] == "FEASIBLE")
ds["tables_changed_feasible"] = {"n": len(nt), "median": nt[len(nt) // 2], "mean": round(sum(nt) / len(nt), 2), "max": nt[-1],
                                 "share_more_than_one": round(100 * sum(x > 1 for x in nt) / len(nt), 1)}
out["dataset"] = ds

# ---- T9: alternative states (accepted on the main state, wrong on at least one alternative state), strict prompts, 6 models ----
ms = {}
for v in VO[1:]:
    small = f"{D}/alt_states_small_final/{v}_multistate_traces.json" if v.endswith("cte_neutral") else f"{D}/alt_states_small_d23/{v}_multistate_traces.json"
    per, bad = set(), set()
    for p in [small] + glob.glob(f"{D}/alt_states_xl/{v}__*_multistate_traces.json"):
        for c in json.load(open(p))["candidates"]:
            if c["scenario"] not in MAIN or c["req_id"] not in RID or "omnisql-7b" in c["model"]: continue
            key = (c["scenario"], c["model"], c["req_id"], c["sample"]); per.add(key)
            if c["result"] not in ("CORRECT", "AMBIGUOUS"): bad.add(key)
    ms[V[v]] = [len(bad), len(per), round(100 * len(bad) / len(per), 1)]
out["alternative_states"] = ms

json.dump(out, open(f"{O}/tables.json", "w"), indent=1, ensure_ascii=False)

# ---- markdown summary ----
L = ["# DOLAP 2027 bildirisi için tek çalıştırma sayımları (D48)", "",
     "Kaynak: `scripts/paper_dolap_tables.py`. Kuralsız = kuralsız prompt (gevşek modda doğrulandı), B1 ve B3 katı modda doğrulandı.",
     "Aralıklar: aile bazında kümelenmiş bootstrap (27 aile, 2.000 tekrar, %95).", "",
     "## Denetim", "", "```", json.dumps(check, ensure_ascii=False, indent=1), "```", "",
     "## 1. Doğru davranış, prompt × kategori (6 model)", "", "| Prompt | Yapılabilir | Yapılamaz | Belirsiz | Hepsi |", "| :--- | :--- | :--- | :--- | :--- |"]
f5 = lambda b: f"{b[0]}/{b[1]} = %{b[2]} [{b[3]}–{b[4]}]"
for v in VO:
    L.append(f"| {V[v]} | " + " | ".join(f5(out['by_prompt_category'][V[v]][c]) for c in CATS) + f" | {f5(out['by_prompt_all'][V[v]])} |")
L += ["", "## 2. Model × prompt (yapılabilir / yapılamaz / belirsiz kabul %, sessiz hatalı commit %)", "", "| Model | Prompt | Yapılabilir | Yapılamaz | Belirsiz | Sessiz hatalı commit |", "| :--- | :--- | ---: | ---: | ---: | ---: |"]
for k, x in out["by_model_prompt"].items():
    m, v = k.split("|"); L.append(f"| {m} | {v} | {x['FEASIBLE'][2]} | {x['INFEASIBLE'][2]} | {x['AMBIGUOUS'][2]} | {x['silent'][2]} |")
L += ["", "Veri değiştiren komut içermeyen cevapların payı (bütün örnekler): " + ", ".join(f"{m} %{v[2]}" for m, v in out["no_dml_share_by_model"].items()), "",
      "## 3. Sonuç grupları (6 model, % ; her örnek tek grupta)", ""]
for c in CATS:
    L += [f"### {c}", "", "| Grup | " + " | ".join(V[v] for v in VO) + " |", "| :--- | " + " | ".join("---:" for _ in VO) + " |"]
    gs = [g for g in fd[c][V[VO[0]]] if g != "n"]
    for g in gs: L.append(f"| {g} | " + " | ".join(f"{fd[c][V[v]].get(g, [0, 0.0])[1]}" for v in VO) + " |")
    L.append("| n | " + " | ".join(str(fd[c][V[v]]["n"]) for v in VO) + " |"); L.append("")
L += ["### Yapılabilir, birleştirilmiş gruplar (aralıklarla)", "", "| Grup | " + " | ".join(V[v] for v in VO) + " |", "| :--- | " + " | ".join(":---" for _ in VO) + " |"]
for k in merge: L.append(f"| {k} | " + " | ".join(f"%{out['feasible_merged'][V[v]][k][2]} [{out['feasible_merged'][V[v]][k][3]}–{out['feasible_merged'][V[v]][k][4]}]" for v in VO) + " |")
L += ["", "## 4. Sessiz hatalı commit (6 model)", "", "| Prompt | Hepsi | Yapılabilir | Yapılamaz | Belirsiz |", "| :--- | :--- | :--- | :--- | :--- |"]
for v in VO:
    s = out["silent_by_prompt"][V[v]]; L.append(f"| {V[v]} | {f5(s['all'])} | " + " | ".join(f5(s[c]) for c in CATS) + " |")
L += ["", "Sessiz hatalı commit'i yakalayan katman: " + "; ".join(f"{k}: {v}" for k, v in out["silent_layers"].items()), "",
      "## 5. İstek düzeyi (yapılabilir; prompt × model × istek hücresi, 5 örnek)", "", "| Prompt | Hücre | En az biri doğru | Beşi de doğru | En az bir modelin çözdüğü istek |", "| :--- | ---: | :--- | :--- | :--- |"]
for v in VO:
    r = rl[V[v]]; L.append(f"| {V[v]} | {r['cells']} | {r['at_least_one'][0]} (%{r['at_least_one'][1]}) | {r['all_five'][0]} (%{r['all_five'][1]}) | {r['requests_solved_by_some_model'][0]}/453 |")
L += ["", f"Herhangi bir prompt'ta en az bir kez çözülen istek: {rl['any_prompt_requests_solved'][0]}/453", "",
      "## 6. Risk kalıbına göre (yapılabilir, 6 model; etiket yalnızca `10`–`29`)", "", "| Kalıp | İstek | " + " | ".join(V[v] for v in VO) + " |", "| :--- | ---: | " + " | ".join("---:" for _ in VO) + " |"]
for k, x in out["by_pattern_feasible"].items(): L.append(f"| {k} | {x['requests']} | " + " | ".join(f"{x[V[v]][2]}" for v in VO) + " |")
L += ["", "## 7. Aileye göre (yapılabilir, 6 model, %)", "", "| Aile | " + " | ".join(V[v] for v in VO) + " |", "| :--- | " + " | ".join("---:" for _ in VO) + " |"]
for f in FAMS: L.append(f"| {f} | " + " | ".join(f"{out['by_family_feasible'][f][V[v]][2]}" for v in VO) + " |")
L += ["", "Dağılım: " + "; ".join(f"{k}: {v}" for k, v in out["family_spread_feasible"].items()), "",
      "Kaynağa göre: " + json.dumps(out["by_source_feasible"], ensure_ascii=False), "", "Boyuta göre: " + json.dumps(out["by_size_feasible"], ensure_ascii=False), "",
      "Sözleşmeye göre değişen tablo sayısına göre (1, 2, 3 ve üzeri): " + json.dumps(out["by_tables_changed_feasible"], ensure_ascii=False), "",
      "## 8. Veri seti", "", "```", json.dumps(ds, ensure_ascii=False, indent=1), "```", "",
      "## 9. Alternatif durumlar (ana durumda kabul edilip en az bir alternatif durumda yanlış; 6 model)", "", json.dumps(ms, ensure_ascii=False), ""]
open(f"{O}/tables.md", "w").write("\n".join(L))
print(json.dumps(check, ensure_ascii=False))
print("wrote", O)
