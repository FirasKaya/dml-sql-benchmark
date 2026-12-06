"""D48 (dataset part): recount the composition of the main dataset from the family folders, for the DOLAP 2027 paper.
For each of the 27 families the schema (schema.sql) and the initial state (reset.sql) are loaded into a throw-away
database, base tables and rows are counted there; requests, alternative states and harness test cases are counted
from the family files, business-rule checks from the audit list of D46. No candidate SQL is run.
Writes paper_dolap/dataset_stats.json and dataset_stats.md. Run from code/:
    python3.12 -W ignore results/full_k5_validation/scripts/paper_dolap_dataset_stats.py
"""
import json, re, subprocess, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, ".")
from runner.scenario_requests import load_requests

DB = "paper_stats_tmp"
O = Path("results/full_k5_validation/paper_dolap"); O.mkdir(parents=True, exist_ok=True)
GROUPS = [("original", "01-07", lambda n: 1 <= n <= 7), ("tpcc_small", "08", lambda n: n == 8),
          ("catalog", "10-20", lambda n: 10 <= n <= 20), ("large", "22-26", lambda n: 22 <= n <= 26),
          ("benchmark_scale", "27-29", lambda n: 27 <= n <= 29)]

def sh(*a, **k):
    r = subprocess.run(list(a), capture_output=True, text=True, **k)
    if r.returncode: raise SystemExit(f"{' '.join(a)[:120]}\n{r.stderr[:800]}")
    return r.stdout

# Business-rule checks: the named checks listed in business_rule_checks.txt (the list of the invariant audit, D46). One line per check: "<family no>|<check name>|<class>|...".
AUDIT = (O / "business_rule_checks.txt").read_text(encoding="utf-8")
CHECKS = Counter(m.group(1) for m in re.finditer(r"^(\d\d)\|[A-Za-z0-9_]+\|[ABKCD]\|", AUDIT, re.M))
def inv_checks(p):
    return CHECKS[Path(p).parent.name[:2]]


R = load_requests()
subprocess.run(["dropdb", "--if-exists", DB], capture_output=True)
sh("createdb", DB)
fam = {}
try:
    for f, reqs in sorted(R.items()):
        d = Path("scenarios") / f
        sh("psql", "-q", "-X", "-v", "ON_ERROR_STOP=1", "-d", DB, "-c", "DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
        sh("psql", "-q", "-X", "-v", "ON_ERROR_STOP=1", "-d", DB, "-f", str(d / "schema.sql"))
        sh("psql", "-q", "-X", "-v", "ON_ERROR_STOP=1", "-d", DB, "-f", str(d / "reset.sql"))
        tabs = sh("psql", "-X", "-At", "-d", DB, "-c",
                  "SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE' ORDER BY 1").split()
        rows = sum(int(sh("psql", "-X", "-At", "-d", DB, "-c", f'SELECT count(*) FROM public."{t}"').strip()) for t in tabs)
        cat = Counter(r["category"] for r in reqs)
        fam[f] = {"tables": len(tabs), "rows": rows, "requests": len(reqs), "feasible": cat["FEASIBLE"], "infeasible": cat["INFEASIBLE"],
                  "ambiguous": cat["AMBIGUOUS"], "checks": inv_checks(d / "invariants.sql"),
                  "states": len(list((d / "states").glob("*.sql"))) if (d / "states").exists() else 0,
                  "test_cases": len(json.load(open(d / "test_cases.json"))) if (d / "test_cases.json").exists() else 0}
        print(f, fam[f], flush=True)
finally:
    subprocess.run(["dropdb", "--if-exists", DB], capture_output=True)

keys = ["tables", "rows", "requests", "feasible", "infeasible", "ambiguous", "checks", "states", "test_cases"]
grp = {}
for g, label, pred in GROUPS:
    ms = [f for f in fam if pred(int(f[:2]))]
    grp[g] = {"label": label, "families": len(ms), **{k: sum(fam[f][k] for f in ms) for k in keys},
              "tables_min": min(fam[f]["tables"] for f in ms), "tables_max": max(fam[f]["tables"] for f in ms),
              "rows_min": min(fam[f]["rows"] for f in ms), "rows_max": max(fam[f]["rows"] for f in ms),
              "requests_min": min(fam[f]["requests"] for f in ms), "requests_max": max(fam[f]["requests"] for f in ms)}
tot = {"families": len(fam), **{k: sum(v[k] for v in fam.values()) for k in keys}}
expected = {"families": 27, "tables": 173, "rows": 558501, "requests": 744, "feasible": 453, "infeasible": 249, "ambiguous": 42,
            "checks": 182, "states": 105, "test_cases": 523}
out = {"families": fam, "groups": grp, "total": tot, "expected_from_appendix_A": expected,
       "matches_appendix_A": {k: tot[k] == v for k, v in expected.items()}}
json.dump(out, open(O / "dataset_stats.json", "w"), indent=1, ensure_ascii=False)
L = ["# Veri setinin bileşimi (D48; aile klasörlerinden ve geçici bir veritabanından sayıldı)", "",
     "Kaynak: `scripts/paper_dolap_dataset_stats.py`. Tablo ve satır sayıları `schema.sql` + `reset.sql` yüklenerek sayıldı.", "",
     "| Grup | Aileler | Aile | Tablo | Başlangıç satırı | İstek | Yapılabilir | Yapılamaz | Belirsiz | Kontrol | Alt. durum | Test vakası |",
     "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
for g, v in grp.items():
    L.append(f"| {g} | {v['label']} | {v['families']} | {v['tables']} | {v['rows']} | {v['requests']} | {v['feasible']} | {v['infeasible']} | {v['ambiguous']} | {v['checks']} | {v['states']} | {v['test_cases']} |")
L.append(f"| **toplam** | | {tot['families']} | {tot['tables']} | {tot['rows']} | {tot['requests']} | {tot['feasible']} | {tot['infeasible']} | {tot['ambiguous']} | {tot['checks']} | {tot['states']} | {tot['test_cases']} |")
L += ["", "Grup içi en küçük–en büyük (tablo; satır; istek): " + "; ".join(
    f"{g}: {v['tables_min']}–{v['tables_max']}; {v['rows_min']}–{v['rows_max']}; {v['requests_min']}–{v['requests_max']}" for g, v in grp.items()), "",
    "Danışman belgesindeki Ek A toplamlarıyla karşılaştırma: " + json.dumps(out["matches_appendix_A"]), "",
    "| Aile | Tablo | Satır | İstek (Y / R / B) | Kontrol | Alt. durum | Test vakası |", "| :--- | ---: | ---: | :--- | ---: | ---: | ---: |"]
for f, v in fam.items():
    L.append(f"| `{f}` | {v['tables']} | {v['rows']} | {v['requests']} ({v['feasible']} / {v['infeasible']} / {v['ambiguous']}) | {v['checks']} | {v['states']} | {v['test_cases']} |")
open(O / "dataset_stats.md", "w").write("\n".join(L) + "\n")
print(json.dumps({"total": tot, "matches": out["matches_appendix_A"]}, ensure_ascii=False))
