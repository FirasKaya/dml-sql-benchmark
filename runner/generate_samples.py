"""
NL-to-SQL Transactions - Generation of samples
Asks a model for k samples per request and prompt condition and stores the raw outputs and the extracted SQL in a
generation cache (results/<suffix>_generation_cache.json). No database is needed. The cache is validated afterwards
with results/full_k5_validation/scripts/qv.py or qv_relaxed_minimal.py.

    python3 runner/generate_samples.py --models local/<name> --variant <variant> \
        --families <family>[,<family>...] --k 5 --temperature 0.7 --suffix <run>

Model names that start with 'local/' use an OpenAI-compatible server (llama.cpp llama-server), see
generator/llm_client.py. The cache is resumable: samples that are already stored with the same prompt hash are
not generated again.
"""

import argparse
import hashlib
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

CODE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(CODE_DIR))

from generator.llm_client import make_client
from generator.prompt_builder import PromptBuilder
from generator.query_extractor import QueryExtractor
from runner.scenario_requests import load_requests

RESULTS_DIR = CODE_DIR / "results"
DEFAULT_VARIANT = "constraint_aware_req_cte_neutral"


def call_with_wait(client, prompt: str, temperature: float) -> Tuple[str, float]:
    """One LLM call; waits and retries on errors. Groq's free tier has a daily token limit per model
    (rolling 24-hour window), so a rate-limit error means waiting until tokens are released, not failing.
    Returns the response and the latency of the successful call only."""
    failures = 0
    while True:
        t0 = time.time()
        try:
            raw = client.generate(prompt, temperature=temperature, max_retries=1)
            return raw, round((time.time() - t0) * 1000.0, 2)
        except Exception as e:  # noqa: BLE001
            rate_limited = "429" in str(e) or "rate_limit" in str(e).lower()
            failures = 0 if rate_limited else failures + 1
            if failures > 10:
                raise
            wait = 300 if rate_limited else 30 * failures
            print(f"  [{client.model}] {'rate limit' if rate_limited else type(e).__name__}; waiting {wait}s "
                  f"({datetime.now().strftime('%H:%M')})", flush=True)
            time.sleep(wait)


def generate(requests, models, k, temperature, variant, cache_file: Path, workers: int = 1,
             offline: bool = False) -> Dict[Tuple[str, str, int], str]:
    """Returns {(model, req_id, sample): extracted_sql}; resumes from the cache.
    The models run in parallel threads because each model has its own daily token limit on Groq.
    workers: parallel requests per model (a llama.cpp server with several slots answers them concurrently).
    offline: use the cache only and never call a model ('--validate-only'); missing samples are an error."""
    cache: Dict[str, Dict[str, Any]] = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}
    builder, extractor = PromptBuilder(), QueryExtractor()
    out: Dict[Tuple[str, str, int], str] = {}
    prompts: Dict[str, str] = {}
    missing: List[str] = []
    total = sum(len(v) for v in requests.values()) * len(models) * k
    lock = threading.Lock()
    progress = {"done": 0}

    def run_model(model: str):
        clients: Dict[str, Any] = {}  # created on first use, so cached runs need no API key or server

        def one_sample(scenario, req, prompt, prompt_hash, s):
            key = f"{model}::{req['req_id']}::{variant}::temp{temperature}::s{s}::schema_domain_v4"
            with lock:
                entry = cache.get(key)
            if not (entry and entry.get("prompt_sha256") == prompt_hash and "extracted_sql" in entry):
                if offline:
                    with lock:
                        missing.append(key)
                    return
                with lock:
                    if "c" not in clients:
                        clients["c"] = make_client(model)
                raw, latency = call_with_wait(clients["c"], prompt, temperature)
                entry = {"model": model, "scenario": scenario, "req_id": req["req_id"], "sample": s,
                         "category": req["category"], "prompt_variant": variant, "temperature": temperature,
                         "prompt_sha256": prompt_hash, "timestamp": datetime.now(timezone.utc).isoformat(),
                         "llm_latency_ms": latency, "raw_response": raw,
                         "extracted_sql": extractor.extract_sql(raw)}
                with lock:
                    cache[key] = entry
                    cache_file.write_text(json.dumps(cache, indent=1), encoding="utf-8")
            with lock:
                out[(model, req["req_id"], s)] = entry["extracted_sql"]
                progress["done"] += 1
                if progress["done"] % 50 == 0:
                    print(f"  generated {progress['done']}/{total} "
                          f"({datetime.now().strftime('%H:%M')})", flush=True)

        tasks = []
        for scenario, reqs in requests.items():
            for req in reqs:
                prompt = builder.build_prompt(scenario, req["prompt"], prompt_variant=variant)
                prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
                with lock:
                    prompts[req["req_id"]] = prompt
                tasks += [(scenario, req, prompt, prompt_hash, s) for s in range(k)]
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            for f in [pool.submit(one_sample, *t) for t in tasks]:
                f.result()

    errors: List[BaseException] = []

    def guarded(model: str):
        try:
            run_model(model)
        except BaseException as e:  # noqa: BLE001
            errors.append(e)

    threads = [threading.Thread(target=guarded, args=(m,)) for m in models]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if errors:
        raise errors[0]
    if missing:
        raise SystemExit(f"{len(missing)} samples are not in {cache_file.name} (e.g. {missing[0]}); "
                         f"run the generation first.")
    # The full prompts are stored once; cache entries refer to them by hash
    cache_file.with_name(cache_file.name.replace("generation_cache", "prompts")).write_text(
        json.dumps(prompts, indent=1), encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True, help="comma-separated model names; 'local/...' names use the llama.cpp server")
    ap.add_argument("--families", required=True, help="comma-separated scenario families, or 'all'")
    ap.add_argument("--variant", default=DEFAULT_VARIANT)
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--suffix", default="run", help="prefix of the cache file in results/")
    ap.add_argument("--workers", type=int, default=1, help="parallel requests per model")
    ap.add_argument("--limit", type=int, default=0, help="only the first N requests of each family (test runs)")
    args = ap.parse_args()

    requests = load_requests()
    if args.families != "all":
        wanted = {f.strip() for f in args.families.split(",") if f.strip()}
        unknown = wanted - set(requests)
        if unknown:
            raise SystemExit(f"Unknown families: {sorted(unknown)}")
        requests = {fam: reqs for fam, reqs in requests.items() if fam in wanted}
    if args.limit:
        requests = {fam: reqs[:args.limit] for fam, reqs in requests.items()}
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    cache_file = RESULTS_DIR / f"{args.suffix}_generation_cache.json"
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    sqls = generate(requests, models, args.k, args.temperature, args.variant, cache_file, workers=args.workers)
    print(f"Generation finished: {len(sqls)} samples in {cache_file}", flush=True)


if __name__ == "__main__":
    main()
