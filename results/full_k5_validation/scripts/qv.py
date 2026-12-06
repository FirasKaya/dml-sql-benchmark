"""Quick single-run validation of full_k5 caches. usage: qv.py OUT.json FAMILY[,FAMILY] cachefile...
Checks prompt hashes, runs the Read Committed single run (runner/harness.py, single_run), writes traces."""
import hashlib, json, sys, time
sys.path.insert(0, '.')
from runner.harness import Harness, single_run
from runner.scenario_requests import load_requests
from generator.prompt_builder import PromptBuilder
out, fams, files = sys.argv[1], sys.argv[2].split(","), sys.argv[3:]
reqs_all = load_requests()
requests = {f: reqs_all[f] for f in fams}
rid2fam = {r["req_id"]: f for f, rs in requests.items() for r in rs}
b = PromptBuilder(); hashes = {}
traces, bad = [], 0
for cf in files:
    cache = json.load(open(cf))
    by_var = {}
    for e in cache.values():
        if "extracted_sql" not in e or e["req_id"] not in rid2fam: continue
        v = e["prompt_variant"]; r = e["req_id"]
        if (r, v) not in hashes:
            req = next(x for x in requests[rid2fam[r]] if x["req_id"] == r)
            hashes[(r, v)] = hashlib.sha256(b.build_prompt(rid2fam[r], req["prompt"], prompt_variant=v).encode()).hexdigest()
        if e["prompt_sha256"] != hashes[(r, v)]: bad += 1; continue
        by_var.setdefault(v, {})[(e["model"], r, e["sample"])] = e["extracted_sql"]
    for v, sqls in by_var.items():
        t0 = time.time()
        tr = single_run(Harness(), requests, sqls)
        for t in tr: t["variant"] = v
        traces += tr
        print(f"{cf.split('/')[-1]} {v}: {len(tr)} in {time.time()-t0:.0f}s", flush=True)
json.dump({"bad_hash": bad, "traces": traces}, open(out, "w"))
print("bad_hash", bad)
