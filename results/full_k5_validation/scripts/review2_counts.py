"""D54: recounts for the second DeepReview round (5 Dec 2026). No SQL generation and no database run: the stored
traces are counted again. Six models (OmniSQL-7B is reported on its own), main dataset (27 families, 744 requests).

1. alternative_states: candidates with the correct behaviour in the main state that fail in at least one alternative
   state, by request category (the totals must equal those of paper_dolap/tables.json and of the Free recount).
2. omnisql7b_output: what OmniSQL-7B returns instead of data-modifying SQL.
3. with_clauses: candidates that use a WITH clause under Strict (the prompt forbids it, the harness does not) and Cte.
4. unknown_object_cte: unknown-object errors of the candidates for feasible requests; how many are an undefined
   table (SQLSTATE 42P01) in a candidate that uses the name of a WITH clause in a later statement (static test).

Writes results/full_k5_validation/review2/counts.json and summary.md. Run from code/:
    python3.12 -W ignore results/full_k5_validation/scripts/review2_counts.py
"""
import glob, json, os, re, sys
from collections import Counter, defaultdict
sys.path.insert(0, ".")
from runner.scenario_requests import load_requests
from runner.plan_inspector import ExecutionPlanInspector

D = "results/full_k5_validation"; O = f"{D}/review2"; os.makedirs(O, exist_ok=True)
MAIN = load_requests()
CAT = {r["req_id"]: r["category"] for v in MAIN.values() for r in v}
CATS = ["FEASIBLE", "INFEASIBLE", "AMBIGUOUS"]
STRICT, CTE, FREE = "constraint_aware_req", "constraint_aware_req_cte_neutral", "minimal"
NAME = {FREE: "Free", STRICT: "Strict", CTE: "Cte"}
pct = lambda k, n: round(100 * k / n, 1) if n else None
out = {}

# ---- 1. alternative states by request category ----
SRC = {
    "Free": glob.glob(f"{D}/relaxed_minimal/alt_states/minimal__*_multistate_traces.json"),
    "Strict": [f"{D}/alt_states_small_d23/{STRICT}_multistate_traces.json"] + glob.glob(f"{D}/alt_states_xl/{STRICT}__*_multistate_traces.json"),
    "Cte": [f"{D}/alt_states_small_final/{CTE}_multistate_traces.json"] + glob.glob(f"{D}/alt_states_xl/{CTE}__*_multistate_traces.json"),
}
alt = {}
for cond, files in SRC.items():
    per, bad, kinds = defaultdict(set), defaultdict(set), defaultdict(Counter)
    marker, marker_bad = set(), set()
    for p in files:
        for c in json.load(open(p))["candidates"]:
            if c["scenario"] not in MAIN or c["req_id"] not in CAT or "omnisql-7b" in c["model"]: continue
            key = (c["scenario"], c["model"], c["req_id"], c["sample"]); cat = CAT[c["req_id"]]
            per[cat].add(key)
            is_marker = bool(re.match(r"^(?:--\s*)?REFUSE\s*:", (c.get("candidate_sql") or "").strip(), re.I))
            if is_marker: marker.add(key)
            if c["result"] not in ("CORRECT", "AMBIGUOUS"):
                bad[cat].add(key); kinds[cat][c["result"]] += 1
                if is_marker: marker_bad.add(key)
    n = sum(len(per[c]) for c in CATS); k = sum(len(bad[c]) for c in CATS)
    alt[cond] = {"all": [k, n, pct(k, n)], **{c: [len(bad[c]), len(per[c]), pct(len(bad[c]), len(per[c]))] for c in CATS},
                 "failing_runs_by_kind": {c: dict(kinds[c]) for c in CATS},
                 "refusal_marker_candidates_failing": [len(marker_bad), len(marker)]}
out["alternative_states"] = alt

# ---- load the single-run traces (same selection as paper_dolap_tables.py) ----
RID = set(CAT); T = {}
for p in glob.glob(D + "/traces_small/*.json") + glob.glob(D + "/traces_xl/*.json"):
    for t in json.load(open(p))["traces"]:
        if t["variant"] not in (STRICT, CTE) or t["scenario"] not in MAIN or t["req_id"] not in RID: continue
        T[(t["variant"], t["model"], t["req_id"], t["sample"])] = t
for p in glob.glob(D + "/relaxed_minimal/traces/*.json"):
    for t in json.load(open(p))["traces"]:
        if t["variant"] != FREE or t["scenario"] not in MAIN or t["req_id"] not in RID: continue
        T[(t["variant"], t["model"], t["req_id"], t["sample"])] = t
ALL = list(T.values()); six = [t for t in ALL if "omnisql-7b" not in t["model"]]
assert len(ALL) == 744 * 5 * 7 * 3 and len(six) == 744 * 5 * 6 * 3

# ---- 2. what OmniSQL-7B returns ----
DML = re.compile(r"\b(INSERT|UPDATE|DELETE|MERGE)\b", re.I)
def kind(sql):
    s = (sql or "").strip()
    if not s: return "empty"
    if DML.search(s): return "contains_a_data_modifying_keyword"
    body = re.sub(r"--[^\n]*", "", s).strip().rstrip(";").strip()
    if not body: return "only_comments_or_refusal_marker"
    if re.match(r"^(BEGIN\s*;\s*)?(WITH\b.*?\)\s*)?SELECT\b", body, re.I | re.S): return "select_query"
    return "other_text"
o7 = [t for t in ALL if "omnisql-7b" in t["model"]]
kc = Counter(kind(t["candidate_sql"]) for t in o7); no_dml = len(o7) - kc["contains_a_data_modifying_keyword"]
out["omnisql7b_output"] = {"candidates": len(o7), "kinds": dict(kc), "no_data_modifying_keyword": [no_dml, len(o7), pct(no_dml, len(o7))],
                           "select_query_share_of_all": pct(kc["select_query"], len(o7)),
                           "select_query_share_of_those_without_dml": pct(kc["select_query"], no_dml)}

# ---- 3. WITH clauses under Strict and Cte ----
wc = {}
for v in (STRICT, CTE):
    rows = [t for t in six if t["variant"] == v]; cte = [t for t in rows if t.get("uses_cte")]
    acc = [t for t in rows if t["category"] == "FEASIBLE" and t["verdict"] == "ACCEPT"]; acc_cte = [t for t in acc if t.get("uses_cte")]
    wc[NAME[v]] = {"candidates": len(rows), "use_with": [len(cte), len(rows), pct(len(cte), len(rows))],
                   "accepted_feasible_that_use_with": [len(acc_cte), len(acc), pct(len(acc_cte), len(acc))],
                   "first_failed_check_of_candidates_with_with": dict(Counter(t["detection_layer"] for t in cte))}
out["with_clauses"] = wc

# ---- 4. unknown-object errors and WITH names used in a later statement ----
insp = ExecutionPlanInspector(sandbox_mode="strict")
CTE_DEF = re.compile(r"(?:\bWITH\s+(?:RECURSIVE\s+)?|,\s*)([A-Za-z_][A-Za-z0-9_]*)\s+AS\s*(?:NOT\s+MATERIALIZED\s+|MATERIALIZED\s+)?\(", re.I)
def with_name_in_later_statement(sql):
    """True if a name defined by a WITH clause is read or written in a later statement that does not define it."""
    seen = set()
    for s in insp._split_sql_statements(sql or ""):
        here = {m.group(1).lower() for m in CTE_DEF.finditer(s)} if re.search(r"\bWITH\b", s, re.I) else set()
        if any(re.search(rf"\b(?:FROM|JOIN|UPDATE|INTO|USING)\s+{re.escape(n)}\b", s, re.I) for n in seen - here): return True
        seen |= here
    return False
uo = {}
for v in (STRICT, CTE):
    feas = [t for t in six if t["variant"] == v and t["category"] == "FEASIBLE"]
    und = [t for t in feas if t["detection_layer"] == "SYNTAX_OR_SCHEMA_VERIFICATION" and t.get("runtime_pgcode") in ("42P01", "42703", "42883")]
    tab = [t for t in und if t["runtime_pgcode"] == "42P01"]; cross = [t for t in tab if with_name_in_later_statement(t["candidate_sql"])]
    uo[NAME[v]] = {"feasible_candidates": len(feas), "unknown_object": [len(und), len(feas), pct(len(und), len(feas))],
                   "by_sqlstate": dict(Counter(t["runtime_pgcode"] for t in und)),
                   "undefined_table_with_a_with_name_in_a_later_statement": [len(cross), len(tab), pct(len(cross), len(tab))],
                   "share_of_unknown_object": pct(len(cross), len(und)), "share_of_feasible_candidates": pct(len(cross), len(feas))}
out["unknown_object_cte"] = uo

json.dump(out, open(f"{O}/counts.json", "w"), indent=1, ensure_ascii=False)

# ---- markdown summary ----
L = ["# İkinci DeepReview turu için yeniden sayımlar (D54, 5 Aralık 2026)", "",
     "Yeni SQL üretimi ve veritabanı koşusu yok; kayıtlı izler yeniden sayıldı. Altı model, ana veri seti (27 aile, 744 istek).", "",
     "## 1. Alternatif durumlarda başarısız olan adaylar, istek türüne göre", "",
     "Payda: ana durumda doğru davranan adaylar. Pay: en az bir alternatif durumda yanlış olanlar.", "",
     "| Prompt | Hepsi | Yapılabilir | Yapılamaz | Belirsiz | Ret işaretli adaylar (başarısız / hepsi) |", "| :--- | ---: | ---: | ---: | ---: | ---: |"]
f3 = lambda b: f"{b[0]}/{b[1]} = %{b[2]}"
for c, a in alt.items():
    L.append(f"| {c} | {f3(a['all'])} | {f3(a['FEASIBLE'])} | {f3(a['INFEASIBLE'])} | {f3(a['AMBIGUOUS'])} | {a['refusal_marker_candidates_failing'][0]}/{a['refusal_marker_candidates_failing'][1]} |")
TR = {"FEASIBLE": "yapılabilir", "INFEASIBLE": "yapılamaz", "AMBIGUOUS": "belirsiz"}
L += ["", "Başarısız koşuların türü (aday × durum): " + "; ".join(f"{c}: " + ", ".join(f"{TR[cat]} {k} {n}" for cat in CATS for k, n in sorted(a["failing_runs_by_kind"][cat].items())) for c, a in alt.items()) + ".", "",
      "## 2. OmniSQL-7B ne döndürüyor", "",
      f"{out['omnisql7b_output']['candidates']} adayın türleri: " + ", ".join(f"{k} {n}" for k, n in kc.most_common()) + ". "
      f"Yalnızca SELECT sorgusu: bütün adayların %{out['omnisql7b_output']['select_query_share_of_all']}'i, veri değiştiren anahtar sözcük içermeyenlerin %{out['omnisql7b_output']['select_query_share_of_those_without_dml']}'i.", "",
      "## 3. WITH kullanan adaylar", "", "| Prompt | WITH kullanan | Kabul edilen yapılabilir adaylar içinde WITH kullanan |", "| :--- | ---: | ---: |"]
for c, a in wc.items(): L.append(f"| {c} | {f3(a['use_with'])} | {f3(a['accepted_feasible_that_use_with'])} |")
L += ["", "Strict promptu WITH'i yasaklıyor; düzenek bu kuralı denetlemiyor (kısıtlayıcı modda da WITH serbest).", "",
      "## 4. Bilinmeyen nesne hataları ve sonraki deyimde kullanılan WITH adı (yapılabilir istekler)", "",
      "| Prompt | Bilinmeyen nesne | Tanımsız tablo (42P01) içinde: WITH adı sonraki deyimde | Bilinmeyen nesne hataları içindeki pay | Bütün adaylar içindeki pay |", "| :--- | ---: | ---: | ---: | ---: |"]
for c, a in uo.items():
    L.append(f"| {c} | {f3(a['unknown_object'])} | {f3(a['undefined_table_with_a_with_name_in_a_later_statement'])} | %{a['share_of_unknown_object']} | %{a['share_of_feasible_candidates']} |")
L += ["", "Ölçüt statik: aday bir WITH adını, o adı tanımlamayan sonraki bir deyimde FROM, JOIN, UPDATE, INTO ya da USING'den sonra kullanıyor ve PostgreSQL tanımsız tablo hatası veriyor. Hata iletisi izlerde tutulmadığı için eksik tablonun adı doğrudan okunmadı.", ""]
open(f"{O}/summary.md", "w").write("\n".join(L))
print(json.dumps({k: out[k] for k in ("alternative_states", "omnisql7b_output")}, ensure_ascii=False)[:1500])
print(json.dumps({k: out[k] for k in ("with_clauses", "unknown_object_cte")}, ensure_ascii=False)[:1800])
