"""
NL-to-SQL Transactions - Scenario Request Records
Loads the natural-language requests of each scenario family from code/scenarios/<family>/requests.json.
Each record holds the request text, its category (FEASIBLE / INFEASIBLE), the request set it belongs to
('pilot' or 'contention'), its state-effect contract, and a reference SQL.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

CODE_DIR = Path(__file__).resolve().parent.parent
SCENARIOS_DIR = CODE_DIR / "scenarios"
# Comparison families (2026-11-22, D30): the BIRD-Interact families were moved out of the main dataset into
# comparison/bird_interact/families/bi_<database>. load_requests() leaves them out unless include_comparison=True
# or the environment variable THESIS_INCLUDE_COMPARISON=1 is set (to re-run the earlier BIRD results).
COMPARISON_DIR = CODE_DIR / "comparison" / "bird_interact" / "families"
COMPARISON_FAMILIES = {p.name for p in COMPARISON_DIR.glob("bi_*") if p.is_dir()}
REQUIRED_KEYS = {"req_id", "request_set", "category", "prompt", "contract", "reference_sql"}
CONTRACT_KEYS = {"expected_target_tables", "target_entities", "expected_affected_rows", "expected_final_state"}


# Requests removed from the main dataset (2026-11-22, D33) without deleting them. They live in
# code/excluded_requests/<family>/requests.json (and their harness test cases in test_cases.json there);
# excluded_requests/index.json lists family, req_id and the reason. load_requests() adds them back only with
# include_excluded=True or THESIS_INCLUDE_EXCLUDED=1 (to re-run the earlier results).
EXCLUDED_DIR = CODE_DIR / "excluded_requests"
EXCLUDED_FILE = EXCLUDED_DIR / "index.json"
EXCLUDED_REQUESTS = ({e["req_id"]: e for e in json.loads(EXCLUDED_FILE.read_text(encoding="utf-8"))}
                     if EXCLUDED_FILE.exists() else {})


# Families removed from the main dataset (2026-11-22, D34) because they do not meet the family standard (D32):
# code/excluded_families/<family>, listed with the reason in excluded_families/index.json. load_requests() adds them
# back only with include_excluded=True or THESIS_INCLUDE_EXCLUDED=1.
EXCLUDED_FAMILIES_DIR = CODE_DIR / "excluded_families"
EXCLUDED_FAMILIES = {p.name for p in EXCLUDED_FAMILIES_DIR.iterdir() if p.is_dir() and not p.name.startswith("_")} \
    if EXCLUDED_FAMILIES_DIR.exists() else set()


def scenario_dir(family: str) -> Path:
    """Folder of a scenario family: code/scenarios/<family>, or the comparison / excluded-families folder."""
    if family in COMPARISON_FAMILIES:
        return COMPARISON_DIR / family
    if family in EXCLUDED_FAMILIES:
        return EXCLUDED_FAMILIES_DIR / family
    return SCENARIOS_DIR / family


# Families built from published benchmarks (2026-11-15). Runners over the original seven families exclude them
# by default so that earlier results stay reproducible.
BENCHMARK_FAMILIES = {"08_tpcc", "09_smallbank"}
# BIRD-Interact families (2026-11-17): one family per BIRD database (built by
# external/bird_interact/build_bird_families.py), also opt-in; since D30 they live in COMPARISON_DIR.
BENCHMARK_FAMILIES |= COMPARISON_FAMILIES
# Catalog families (senaryo_katalogu.md, 2026-11-18) carry a family.json; they are opt-in as well, so that runs over the
# original seven families stay reproducible.
CATALOG_FAMILIES = {p.parent.name for p in SCENARIOS_DIR.glob("*/family.json")
                    if json.loads(p.read_text(encoding="utf-8")).get("opt_in", True)}
BENCHMARK_FAMILIES |= CATALOG_FAMILIES


def load_requests(request_set: Optional[str] = None, include_comparison: Optional[bool] = None,
                  include_excluded: Optional[bool] = None) -> Dict[str, List[Dict[str, Any]]]:
    """
    Returns {scenario_family: [request, ...]} for all main-dataset families, optionally filtered by request set.
    The comparison families (BIRD-Interact) are added only with include_comparison=True or THESIS_INCLUDE_COMPARISON=1;
    the excluded requests (EXCLUDED_REQUESTS) only with include_excluded=True or THESIS_INCLUDE_EXCLUDED=1.
    Each request also exposes its contract as 'contract_override' (the key used by the runners).
    """
    if include_comparison is None:
        include_comparison = os.environ.get("THESIS_INCLUDE_COMPARISON") == "1"
    if include_excluded is None:
        include_excluded = os.environ.get("THESIS_INCLUDE_EXCLUDED") == "1"
    req_files = sorted(SCENARIOS_DIR.glob("*/requests.json"))
    if include_comparison:
        req_files += sorted(COMPARISON_DIR.glob("*/requests.json"))
    if include_excluded:
        req_files += sorted(EXCLUDED_FAMILIES_DIR.glob("*/requests.json")) + sorted(EXCLUDED_DIR.glob("*/requests.json"))
    requests: Dict[str, List[Dict[str, Any]]] = {}
    for req_file in req_files:
        records = json.loads(req_file.read_text(encoding="utf-8"))
        selected = []
        for rec in records:
            missing = REQUIRED_KEYS - rec.keys()
            if missing:
                raise ValueError(f"{req_file}: request {rec.get('req_id')} is missing {sorted(missing)}")
            missing_contract = CONTRACT_KEYS - rec["contract"].keys()
            if missing_contract:
                raise ValueError(f"{req_file}: contract of {rec['req_id']} is missing {sorted(missing_contract)}")
            if rec["req_id"] in EXCLUDED_REQUESTS and not include_excluded:
                continue
            if request_set is None or rec["request_set"] == request_set:
                selected.append({**rec, "contract_override": rec["contract"]})
        if selected:
            requests.setdefault(req_file.parent.name, []).extend(selected)
    return requests
