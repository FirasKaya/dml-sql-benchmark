"""Paired family-level bootstrap for the differences between the prompt conditions, leave-one-family-out sensitivity, and two counts on the weight of families.

No SQL is generated and no database is used: the stored validation traces are recounted.
Six models (OmniSQL-7B excluded, as in the paper), 27 families, 744 requests, 5 candidates per request and prompt.

Settings (which validation mode each prompt condition is counted in):
  paper        Free in the permissive mode, Strict and Cte in the restrictive mode (the cells of the paper)
  permissive   all three in the permissive mode   (Strict and Cte: mode_cross/)
  restrictive  all three in the restrictive mode  (Free: its strict run in traces_small/ and traces_xl/)

Bootstrap: the same procedure as paper_dolap_tables.py (percentile intervals, 2,000 replicates, whole families
resampled as 27 clusters, seed 20261202, the same sequence of draws). Paired: in every replicate the same drawn
families are used for all three prompt conditions, and the differences are computed within the replicate.
The script first checks that it reproduces the published marginal intervals (paper_dolap/tables.json) and the
published cells of the two modes (mode_cross/counts.json) exactly.

Measures: (a) accepted candidates for feasible requests, (b) correct behaviour for infeasible requests,
(c) correct behaviour for ambiguous requests, (d) silent incorrect changes among all candidates.

Writes paired_bootstrap/counts.json. Run from the root of the repository:
    python3 -W ignore results/full_k5_validation/scripts/paired_bootstrap.py
"""
import glob, json, os, random, sys
from collections import Counter
sys.path.insert(0, ".")
from runner.scenario_requests import load_requests

D = "results/full_k5_validation"; O = f"{D}/paired_bootstrap"; os.makedirs(O, exist_ok=True)
MAIN = load_requests(); RID = {r["req_id"] for v in MAIN.values() for r in v}
FAMS = sorted(MAIN)
V = {"minimal": "Free", "constraint_aware_req": "Strict", "constraint_aware_req_cte_neutral": "Cte"}
OLD = {"Free": "Kuralsız", "Strict": "B1", "Cte": "B3"}          # prompt names in paper_dolap/tables.json
P = ["Free", "Strict", "Cte"]
PAIRS = [("Strict", "Free"), ("Strict", "Cte"), ("Free", "Cte")]
REPS, SEED = 2000, 20261202
key = lambda t: (t["variant"], t["model"], t["req_id"], str(t["sample"]))
is6 = lambda t: "omnisql-7b" not in t["model"]
acc = lambda t: t["verdict"] == "ACCEPT"
sil = lambda t: bool(t["is_silent_unsafe_commit"])
MEASURES = {"feasible_accepted": ("FEASIBLE", acc), "infeasible_correct": ("INFEASIBLE", acc),
            "ambiguous_correct": ("AMBIGUOUS", acc), "silent_incorrect_all": (None, sil)}

# ---- load the stored traces ----
S = {}                                                           # restrictive run, all three prompt conditions
for p in glob.glob(D + "/traces_small/*.json") + glob.glob(D + "/traces_xl/*.json"):
    for t in json.load(open(p))["traces"]:
        if t["variant"] in V and t["scenario"] in MAIN and t["req_id"] in RID: S[key(t)] = t
R = {}                                                           # permissive run of the Free candidates
for p in glob.glob(D + "/relaxed_minimal/traces/*.json"):
    for t in json.load(open(p))["traces"]:
        if t["variant"] == "minimal" and t["scenario"] in MAIN and t["req_id"] in RID: R[key(t)] = t
X = {}                                                           # permissive rerun of the flagged Strict and Cte candidates
for p in glob.glob(D + "/mode_cross/traces/*.json"):
    for t in json.load(open(p))["traces"]:
        if not t["control"]: X[key(t)] = t
assert len(S) == 3 * 744 * 7 * 5 and len(R) == 744 * 7 * 5, (len(S), len(R))


def rows(prompt, mode):
    v = next(k for k, n in V.items() if n == prompt)
    strict = [t for t in S.values() if t["variant"] == v and is6(t)]
    if mode == "restrictive": out = strict
    elif v == "minimal": out = [R[key(t)] for t in strict]
    else: out = [X.get(key(t), t) for t in strict]
    assert len(out) == 744 * 6 * 5, (prompt, mode, len(out))
    return out


SETTINGS = {"paper": {"Free": "permissive", "Strict": "restrictive", "Cte": "restrictive"},
            "permissive": {p: "permissive" for p in P}, "restrictive": {p: "restrictive" for p in P}}
CELL = {(p, m): rows(p, m) for p in P for m in ("permissive", "restrictive")}

# per (prompt, mode, measure): family -> [numerator, denominator]
PER = {}
for (p, m), tr in CELL.items():
    for name, (cat, num) in MEASURES.items():
        per = {f: [0, 0] for f in FAMS}
        for t in tr:
            if cat is None or t["category"] == cat:
                per[t["scenario"]][1] += 1; per[t["scenario"]][0] += bool(num(t))
        PER[(p, m, name)] = per

DRAWS = []
_rng = random.Random(SEED)
for _ in range(REPS): DRAWS.append(_rng.choices(FAMS, k=len(FAMS)))      # the draws of paper_dolap_tables.boot


def pct(per, fams):
    k = sum(per[f][0] for f in fams); n = sum(per[f][1] for f in fams)
    return (100 * k / n) if n else None


def interval(vals):
    vals = sorted(vals)
    return [round(vals[int(0.025 * len(vals))], 1), round(vals[int(0.975 * len(vals)) - 1], 1)]


def marginal(per):
    k = sum(v[0] for v in per.values()); n = sum(v[1] for v in per.values())
    vals = [x for x in (pct(per, d) for d in DRAWS) if x is not None]
    return [k, n, round(100 * k / n, 1)] + interval(vals)


out = {"method": {"replicates": REPS, "seed": SEED, "clusters": len(FAMS), "interval": "percentile, 95%",
                  "models": 6, "candidates_per_prompt": 744 * 6 * 5,
                  "paired": "the same drawn families for the three prompt conditions in every replicate"},
       "settings": SETTINGS}

# ---- step 1: the published numbers are reproduced ----
TJ = json.load(open(f"{D}/paper_dolap/tables.json")); MC = json.load(open(f"{D}/mode_cross/counts.json"))["cells_six_models"]
rep = {"marginals": {}, "mismatches": []}
for name, (cat, _) in MEASURES.items():
    rep["marginals"][name] = {}
    for p in P:
        got = marginal(PER[(p, SETTINGS["paper"][p], name)])
        want = TJ["by_prompt_category"][OLD[p]][cat] if cat else TJ["silent_by_prompt"][OLD[p]]["all"]
        rep["marginals"][name][p] = {"recomputed": got, "tables_json": want, "equal": got == want}
        if got != want: rep["mismatches"].append([name, p, got, want])
for p in P:
    for m in ("permissive", "restrictive"):
        for name, (cat, _) in MEASURES.items():
            per = PER[(p, m, name)]; k = sum(v[0] for v in per.values()); n = sum(v[1] for v in per.values())
            want = MC[f"{p}|{m}"][cat if cat else "silent"]
            if [k, n, round(100 * k / n, 1)] != want: rep["mismatches"].append([name, p, m, [k, n], want])
out["reproduction"] = rep
assert not rep["mismatches"], rep["mismatches"]

# ---- step 2: paired differences ----
paired = {}
for s, modes in SETTINGS.items():
    paired[s] = {}
    for name in MEASURES:
        per = {p: PER[(p, modes[p], name)] for p in P}
        point = {p: pct(per[p], FAMS) for p in P}
        reps = []
        for d in DRAWS:
            x = {p: pct(per[p], d) for p in P}
            if None not in x.values(): reps.append(x)
        paired[s][name] = {"rate": {p: round(point[p], 1) for p in P}, "replicates_used": len(reps), "differences": {}}
        for a, b in PAIRS:
            diffs = sorted(x[a] - x[b] for x in reps); lo, hi = interval(diffs)
            rlo, rhi = diffs[int(0.025 * len(diffs))], diffs[int(0.975 * len(diffs)) - 1]      # unrounded bounds decide the flag
            paired[s][name]["differences"][f"{a}-{b}"] = {
                "difference": round(point[a] - point[b], 1), "ci95": [lo, hi], "ci95_unrounded": [round(rlo, 3), round(rhi, 3)],
                "ci_excludes_zero": bool(rlo > 0 or rhi < 0),
                "share_of_replicates_positive": round(100 * sum(x > 0 for x in diffs) / len(diffs), 1)}
out["paired_differences"] = paired

# ---- step 3: leave one family out ----
lofo = {}
for s, modes in SETTINGS.items():
    lofo[s] = {}
    for name in ("feasible_accepted", "silent_incorrect_all"):
        per = {p: PER[(p, modes[p], name)] for p in P}
        full = {p: pct(per[p], FAMS) for p in P}
        full_order = sorted(P, key=lambda p: -full[p])
        table = {}; changed = []
        for f in FAMS:
            rest = [g for g in FAMS if g != f]; x = {p: pct(per[p], rest) for p in P}
            order = sorted(P, key=lambda p: -x[p])
            table[f] = {**{p: round(x[p], 1) for p in P}, "order": ">".join(order)}
            if order != full_order: changed.append(f)
        lofo[s][name] = {"all_families": {**{p: round(full[p], 1) for p in P}, "order": ">".join(full_order)},
                         "range": {p: {"min": min(table[f][p] for f in FAMS), "min_without": min(FAMS, key=lambda f: table[f][p]),
                                       "max": max(table[f][p] for f in FAMS), "max_without": max(FAMS, key=lambda f: table[f][p])} for p in P},
                         "order_changes_without": changed, "by_family_left_out": table}
out["leave_one_family_out"] = lofo

# ---- step 4: weight of the families and sign of the differences per family ----
per = {p: PER[(p, SETTINGS["paper"][p], "feasible_accepted")] for p in P}
n_all = sum(v[1] for v in per["Free"].values())
assert all(per[p][f][1] == per["Free"][f][1] for p in P for f in FAMS)
share = sorted(((f, per["Free"][f][1], round(100 * per["Free"][f][1] / n_all, 1)) for f in FAMS), key=lambda x: -x[1])
weights = {"feasible_candidates_per_prompt": n_all, "largest_five": [{"family": f, "candidates": n, "share": s} for f, n, s in share[:5]],
           "largest_five_share": round(100 * sum(n for _, n, _ in share[:5]) / n_all, 1),
           "by_family": {f: {"candidates": n, "share": s} for f, n, s in sorted(share)}}
signs = {}
for s, modes in SETTINGS.items():
    signs[s] = {}
    for name in ("feasible_accepted", "silent_incorrect_all"):
        pr = {p: PER[(p, modes[p], name)] for p in P}; signs[s][name] = {}
        for a, b in PAIRS:
            c = Counter()
            for f in FAMS:
                ka, na = pr[a][f]; kb, nb = pr[b][f]; d = ka * nb - kb * na          # sign of ka/na - kb/nb, exact
                c["positive" if d > 0 else "negative" if d < 0 else "zero"] += 1
            signs[s][name][f"{a}-{b}"] = {k: c.get(k, 0) for k in ("positive", "negative", "zero")}
by_fam = {f: {p: round(100 * per[p][f][0] / per[p][f][1], 1) for p in P} for f in FAMS}
out["family_weights_feasible"] = weights
out["sign_of_difference_per_family"] = signs
out["feasible_accepted_by_family_paper_cells"] = by_fam

json.dump(out, open(f"{O}/counts.json", "w"), indent=1, ensure_ascii=False)

for name in MEASURES:                                            # the cells of the paper: difference in points [95% interval]
    print(name, {k: [d["difference"], d["ci95"]] for k, d in paired["paper"][name]["differences"].items()})
print(f"written: {O}/counts.json")
