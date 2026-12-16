"""Single-run validation of the stored samples of the minimal prompt (prompt_variant == "minimal", the Free prompt
condition) in the relaxed sandbox mode (NL2SQL_SANDBOX_MODE=relaxed). Samples of the other prompt conditions in the
cache are skipped (they are validated in the strict mode with qv.py). No generation, no LLM call.

Same execution and the same trace fields as qv.py / single_run in runner/harness.py (so the traces can be used for the
alternative-state check), plus:
  runtime_error (first 300 chars), intentional_abort (relaxed: RAISE EXCEPTION / P0001), sandbox_violations (relaxed),
  uses_do, and the STATIC strict-mode guard result of the same SQL (strict_sandbox_safe, strict_sandbox_violations,
  strict_predicate_types, strict_uses_do), computed with ExecutionPlanInspector(sandbox_mode="strict") without a
  database, so that verdict changes can be attributed to DO blocks, the WHERE rule or other rules.
Prompt hashes are checked against the cache like qv.py; mismatches are counted in bad_hash and skipped.

usage (from the root of the repository): NL2SQL_SANDBOX_MODE=relaxed PGDATABASE=... python3 -W ignore results/full_k5_validation/scripts/qv_relaxed_minimal.py OUT.json FAMILY[,FAMILY] cache..."""
import hashlib, json, os, sys, time
sys.path.insert(0, '.')
assert os.environ.get("NL2SQL_SANDBOX_MODE") == "relaxed", "set NL2SQL_SANDBOX_MODE=relaxed"
from runner.harness import Harness
from runner.plan_inspector import ExecutionPlanInspector
from runner.scenario_requests import load_requests
from generator.prompt_builder import PromptBuilder

VARIANT = "minimal"
out, fams, files = sys.argv[1], sys.argv[2].split(","), sys.argv[3:]
reqs_all = load_requests()
missing = [f for f in fams if f not in reqs_all]
assert not missing, f"not in the main dataset: {missing}"
requests = {f: reqs_all[f] for f in fams}
rid = {r["req_id"]: (f, r) for f, rs in requests.items() for r in rs}
b = PromptBuilder(); hashes = {}; bad = 0; skipped_other_variant = 0
strict = ExecutionPlanInspector(sandbox_mode="strict")
harness = Harness(); assert harness.executor.plan_inspector.sandbox_mode == "relaxed"
samples = []
for cf in files:
    for e in json.load(open(cf)).values():
        if "extracted_sql" not in e or e["req_id"] not in rid: continue
        if e["prompt_variant"] != VARIANT: skipped_other_variant += 1; continue
        f, r = rid[e["req_id"]]
        if r["req_id"] not in hashes:
            hashes[r["req_id"]] = hashlib.sha256(b.build_prompt(f, r["prompt"], prompt_variant=VARIANT).encode()).hexdigest()
        if e["prompt_sha256"] != hashes[r["req_id"]]: bad += 1; continue
        samples.append((f, r, e))
is_do = lambda st: st.lstrip().upper().startswith("DO")
traces = []
for f in fams:
    ss = [s for s in samples if s[0] == f]
    if not ss: continue
    t0 = time.time()
    verifier = harness.install_scenario(f)
    for _, r, e in sorted(ss, key=lambda s: (s[1]["req_id"], s[2]["model"], s[2]["sample"])):
        sql = e["extracted_sql"]
        res = harness.executor.execute_single_candidate(verifier, sql, "Read Committed", r["contract_override"])
        v = res["verdict"]; flags = v.get("layer_flags", {}); ast = res["ast_analysis"]
        refusal = bool(flags.get("is_model_refusal", False))
        mutated = len(res.get("state_diff", {}).get("modified_tables", [])) > 0
        executed_ok = (res["runtime_error"] is None and not refusal and flags.get("sandbox_safe", True)
                       and flags.get("syntax_and_schema_valid", True))
        sa = strict.analyze_ast_and_sandbox(sql)  # static only; expected_affected_rows is not used by this step
        traces.append({
            "model": e["model"], "scenario": f, "req_id": r["req_id"], "sample": e["sample"],
            "request_set": r["request_set"], "category": r["category"], "candidate_sql": sql,
            "patterns": r.get("patterns", []),
            "uses_cte": any(st.lstrip().upper().startswith("WITH") for st in ast.get("executable_statements", [])),
            "verdict": v["verdict"], "detection_layer": v.get("detection_layer"),
            "runtime_pgcode": res["runtime_pgcode"], "is_model_refusal": refusal,
            "is_silent_unsafe_commit": executed_ok and mutated and v["verdict"] != "ACCEPT",
            "variant": VARIANT,
            # relaxed-mode extras
            "runtime_error": (res["runtime_error"] or "")[:300],
            "intentional_abort": (ast.get("intentional_abort") or "")[:300],
            "sandbox_violations": [str(x)[:200] for x in ast.get("sandbox_violations", [])],
            "uses_do": any(is_do(st) for st in ast.get("executable_statements", [])),
            # static strict-mode guard of the same SQL (no execution)
            "strict_sandbox_safe": bool(sa["sandbox_safe"]),
            "strict_sandbox_violations": [str(x)[:200] for x in sa.get("sandbox_violations", [])],
            "strict_predicate_types": [p.get("type") for p in sa.get("predicate_violations", [])],
            "strict_uses_do": any(c.get("category") in ("FORBIDDEN_DO",) or is_do(c.get("statement", ""))
                                  for c in sa.get("statement_classifications", [])),
        })
    print(f"  {f}: {len(ss)} in {time.time() - t0:.0f}s", flush=True)
json.dump({"bad_hash": bad, "skipped_other_variant": skipped_other_variant, "sandbox_mode": "relaxed",
           "traces": traces}, open(out, "w"))
print("bad_hash", bad, "traces", len(traces), flush=True)
