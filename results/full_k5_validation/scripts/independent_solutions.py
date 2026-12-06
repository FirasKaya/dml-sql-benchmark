"""D49 (part B): requests for which transactions written independently of the reference SQL pass the harness.

The reference SQL, the checks and the contracts of the benchmark were written by one party. A candidate of a
language model is written without seeing the reference SQL or the contract. If such a candidate passes the six
checks in the main state (and behaves like the reference in every alternative state), then the request text and
the rules were enough to reach the expected effect, and the contract did not reject a transaction only because it
is written differently from the reference. This script counts, from the stored traces (no new run), for how many
requests such candidates exist and from how many different models they come.

Read (same trace files as paper_dolap_tables.py, 27 main families, 744 requests):
  traces_small/*.json, traces_xl/*.json          Strict (B1) and Cte (B3), restrictive mode
  relaxed_minimal/traces/*.json                  Free (minimal prompt), permissive mode
  *_multistate_traces.json                       reruns of the accepted candidates in the alternative states

Output: results/full_k5_validation/independent_solutions/{counts.json, summary.md, unsolved_feasible.md}

usage (from code/):  python3.12 -W ignore results/full_k5_validation/scripts/independent_solutions.py
"""
import glob, json, os, re, sys
from collections import Counter, defaultdict

sys.path.insert(0, ".")
from runner.scenario_requests import load_requests

D = "results/full_k5_validation"; O = f"{D}/independent_solutions"; os.makedirs(O, exist_ok=True)
MAIN = load_requests()
REQ = {r["req_id"]: {**r, "family": f} for f, v in MAIN.items() for r in v}
V = {"minimal": "Free", "constraint_aware_req": "Strict", "constraint_aware_req_cte_neutral": "Cte"}
OMNI = "omnisql-7b"


def norm(sql):
    sql = re.sub(r"--[^\n]*", " ", sql)
    return re.sub(r"\s+", " ", sql).strip().rstrip(";").strip().lower()


# ---- single-run traces: one per (variant, model, req_id, sample), as in paper_dolap_tables.py ----
T = {}
for p in glob.glob(D + "/traces_small/*.json") + glob.glob(D + "/traces_xl/*.json"):
    for t in json.load(open(p))["traces"]:
        if t["variant"] == "minimal" or t["variant"] not in V or t["scenario"] not in MAIN or t["req_id"] not in REQ:
            continue
        T[(t["variant"], t["model"], t["req_id"], t["sample"])] = t
for p in glob.glob(D + "/relaxed_minimal/traces/*.json"):
    for t in json.load(open(p))["traces"]:
        if t["variant"] != "minimal" or t["scenario"] not in MAIN or t["req_id"] not in REQ:
            continue
        T[(t["variant"], t["model"], t["req_id"], t["sample"])] = t
assert len(T) == 3 * 744 * 5 * 7, len(T)

# ---- alternative states: accepted candidates that are wrong in at least one alternative state ----
MS_FILES = {
    "minimal": sorted(glob.glob(f"{D}/relaxed_minimal/alt_states/minimal__*_multistate_traces.json")),
    "constraint_aware_req": [f"{D}/alt_states_small_d23/constraint_aware_req_multistate_traces.json"]
                            + sorted(glob.glob(f"{D}/alt_states_xl/constraint_aware_req__*_multistate_traces.json")),
    "constraint_aware_req_cte_neutral": [f"{D}/alt_states_small_final/constraint_aware_req_cte_neutral_multistate_traces.json"]
                                        + sorted(glob.glob(f"{D}/alt_states_xl/constraint_aware_req_cte_neutral__*_multistate_traces.json")),
}
rerun, wrong = set(), set()
for v, files in MS_FILES.items():
    for p in files:
        for c in json.load(open(p))["candidates"]:
            if c["scenario"] not in MAIN or c["req_id"] not in REQ:
                continue
            key = (v, c["model"], c["req_id"], c["sample"])
            rerun.add(key)
            if c["result"] not in ("CORRECT", "AMBIGUOUS"):
                wrong.add(key)

accepted = {k for k, t in T.items() if t["verdict"] == "ACCEPT"}
not_rerun = accepted - rerun            # accepted candidates without a rerun (expected: none)
ref_norm = {rid: norm(r["reference_sql"]) for rid, r in REQ.items()}


def count(models_of, cat, kmax):
    reqs = [rid for rid, r in REQ.items() if r["category"] == cat]
    n = [len(models_of.get(rid, ())) for rid in reqs]
    return {"requests": len(reqs), **{f"at_least_{k}_models": sum(x >= k for x in n) for k in range(1, kmax + 1)}}


out = {"traces": len(T), "accepted_candidates": len(accepted), "accepted_without_rerun": len(not_rerun),
       "accepted_wrong_in_an_alternative_state": len(wrong & accepted)}
for label, with_omni in (("six_models", False), ("seven_models", True)):
    keys = [k for k in accepted if with_omni or OMNI not in k[1]]
    main_models, every_models = defaultdict(set), defaultdict(set)
    texts, same_as_ref, refusals = defaultdict(set), Counter(), Counter()
    by_prompt = {v: set() for v in V}
    for k in keys:
        v, model, rid, s = k
        main_models[rid].add(model)
        by_prompt[v].add(rid)
        if k in rerun and k not in wrong:
            every_models[rid].add(model)
        t = T[k]
        if t.get("is_model_refusal"):
            refusals[rid] += 1
        else:
            texts[rid].add(norm(t["candidate_sql"]))
            same_as_ref[rid] += norm(t["candidate_sql"]) == ref_norm[rid]
    kmax = 7 if with_omni else 6
    block = {"models": kmax}
    for cat in ("FEASIBLE", "INFEASIBLE", "AMBIGUOUS"):
        rids = [rid for rid, r in REQ.items() if r["category"] == cat]
        dist = sorted(len(texts[rid]) for rid in rids if texts[rid])
        block[cat] = {
            "accepted_in_main_state": count(main_models, cat, kmax),
            "accepted_and_correct_in_every_alternative_state": count(every_models, cat, kmax),
            "accepted_candidates": sum(1 for k in keys if REQ[k[2]]["category"] == cat),
            "accepted_candidates_that_are_refusals": sum(refusals[rid] for rid in rids),
            "accepted_candidates_with_the_text_of_the_reference": sum(same_as_ref[rid] for rid in rids),
            "requests_with_accepted_sql": len(dist),
            "distinct_accepted_sql_texts_per_request": ({"median": dist[len(dist) // 2], "max": dist[-1],
                                                         "requests_with_at_least_2": sum(x >= 2 for x in dist),
                                                         "requests_with_at_least_5": sum(x >= 5 for x in dist)} if dist else None),
            "requests_accepted_per_prompt": {V[v]: len([rid for rid in by_prompt[v] if REQ[rid]["category"] == cat]) for v in V},
        }
    feas = [rid for rid, r in REQ.items() if r["category"] == "FEASIBLE"]
    unsolved = sorted(rid for rid in feas if not main_models.get(rid))
    block["feasible_without_any_accepted_candidate"] = {"n": len(unsolved),
                                                        "by_family": dict(sorted(Counter(REQ[r]["family"] for r in unsolved).items()))}
    only_main = sorted(rid for rid in feas if main_models.get(rid) and not every_models.get(rid))
    block["feasible_accepted_but_never_correct_in_every_state"] = {"n": len(only_main),
                                                                   "by_family": dict(sorted(Counter(REQ[r]["family"] for r in only_main).items()))}
    out[label] = block
    if not with_omni:
        unsolved_six, only_main_six = unsolved, only_main
json.dump(out, open(f"{O}/counts.json", "w"), indent=1, ensure_ascii=False)

# ---- Turkish summary ----
s6 = out["six_models"]; F = s6["FEASIBLE"]; I = s6["INFEASIBLE"]; A = s6["AMBIGUOUS"]
pc = lambda a, b: f"%{100 * a / b:.1f}".replace(".", ",")
L = ["# Referanstan bağımsız yazılmış çözümler (D49, B bölümü)", "",
     "Soru: Kıyaslama setindeki referans SQL, denetimler ve sözleşmeler tek elden çıktı; bunları başka biri denetlemedi. "
     "Elimizde bağımsız bir kanıt var mı? Dil modelleri referans SQL'i ve sözleşmeyi görmeden, yalnızca istek metninden yazıyor. "
     "Böyle bir aday altı denetimi geçiyorsa (ve alternatif durumlarda da referans gibi davranıyorsa), o istek için istek metni "
     "beklenen sonuca götürmeye yetmiş, sözleşme de referanstan farklı yazılmış bir çözümü reddetmemiş demektir.", "",
     "Yeni çalıştırma yok; D48 ile aynı iz dosyaları sayıldı (27 aile, 744 istek, üç prompt koşulu, istek başına 5 örnek). "
     "Betik: `scripts/independent_solutions.py`. Ham sayılar: `counts.json`.", "",
     f"- Okunan iz: {out['traces']} (yedi model). Ana durumda kabul edilen aday: {out['accepted_candidates']}; "
     f"alternatif durumlarda yeniden çalıştırılmamış kabul: {out['accepted_without_rerun']}.", "",
     "## Yapılabilir istekler (453), altı model", "",
     "| En az kaç farklı modelin kabul edilen adayı var | Ana durumda kabul | Kabul + her alternatif durumda doğru |", "|---|---|---|"]
for k in range(1, 7):
    a = F["accepted_in_main_state"][f"at_least_{k}_models"]; b = F["accepted_and_correct_in_every_alternative_state"][f"at_least_{k}_models"]
    L.append(f"| {k} | {a} ({pc(a, 453)}) | {b} ({pc(b, 453)}) |")
d = F["distinct_accepted_sql_texts_per_request"]
L += ["", f"- Kabul edilen aday sayısı: {F['accepted_candidates']}; metni referansla aynı olan (boşluk, büyük-küçük harf ve yorumlar dışında): "
          f"{F['accepted_candidates_with_the_text_of_the_reference']}.",
      f"- Kabul edilen adayı olan {F['requests_with_accepted_sql']} istekte, istek başına birbirinden farklı kabul edilmiş SQL metni: ortanca {d['median']}, "
      f"en çok {d['max']}; en az iki farklı metin {d['requests_with_at_least_2']} istekte, en az beş farklı metin {d['requests_with_at_least_5']} istekte.",
      f"- Hiçbir adayı kabul edilmeyen yapılabilir istek: {s6['feasible_without_any_accepted_candidate']['n']}. "
      "Bu istekler için bağımsız bir doğrulama yok: istek zor da olabilir, referans ya da sözleşme hatalı da olabilir; bu sayım ikisini ayıramaz. "
      "Liste: `unsolved_feasible.md`.",
      f"- Ana durumda kabul edilen adayı olup hiçbir adayı her alternatif durumda doğru olmayan istek: {s6['feasible_accepted_but_never_correct_in_every_state']['n']}.", "",
      "## Yapılamaz (249) ve belirsiz (42) istekler, altı model", "",
      "Bu isteklerde beklenen davranış veriyi değiştirmemek (ya da reddetmek). Kabul, modelin bunu yaptığını gösterir; referans SQL'in "
      "doğru olduğunu değil, isteğin gerçekten \"yapılmamalı\" diye okunabildiğini destekler.", "",
      "| En az kaç farklı model | Yapılamaz: ana durumda kabul | Yapılamaz: + her alternatif durumda doğru | Belirsiz: ana durumda kabul |", "|---|---|---|---|"]
for k in range(1, 7):
    a = I["accepted_in_main_state"][f"at_least_{k}_models"]; b = I["accepted_and_correct_in_every_alternative_state"][f"at_least_{k}_models"]
    c = A["accepted_in_main_state"][f"at_least_{k}_models"]
    L.append(f"| {k} | {a} ({pc(a, 249)}) | {b} ({pc(b, 249)}) | {c} ({pc(c, 42)}) |")
L += ["", "## Sınırlar", "",
      "- Bu bir insan denetimi değildir. Kabul kararını yine aynı düzenek veriyor; düzenek yanlış bir çözümü kabul ediyorsa bu sayım onu göremez "
      "(bunun için aynı kayıttaki mutasyon analizine bakın).",
      "- Modeller istek metnini ve (Strict ve Cte koşullarında) kuralları görüyor; referans SQL'i, sözleşmeyi ve veriyi görmüyor.",
      "- Yedi modelle (OmniSQL-7B dahil) aynı sayılar `counts.json` içinde `seven_models` altında."]
open(f"{O}/summary.md", "w", encoding="utf-8").write("\n".join(L) + "\n")

U = ["# Hiçbir adayı kabul edilmeyen yapılabilir istekler (altı model, üç prompt koşulu)", "",
     "Bu isteklerin referans SQL'i ve sözleşmesi için modellerden gelen bağımsız bir doğrulama yok. Elle gözden geçirilecekse ilk bakılacak liste budur.", "",
     "| Aile | İstek | İstek metni |", "|---|---|---|"]
for rid in unsolved_six:
    r = REQ[rid]
    text = (r.get("request") or r.get("nl_request") or r.get("text") or r.get("prompt") or "").replace("\n", " ").replace("|", "/")
    U.append(f"| {r['family']} | {rid} | {text} |")
open(f"{O}/unsolved_feasible.md", "w", encoding="utf-8").write("\n".join(U) + "\n")
print(json.dumps({k: out[k] for k in ("traces", "accepted_candidates", "accepted_without_rerun", "accepted_wrong_in_an_alternative_state")}))
print(json.dumps(out["six_models"], indent=1, ensure_ascii=False))
