"""
NL-to-SQL Transactions - Scenario Request Records
Loads the natural-language requests of each scenario family from scenarios/<family>/requests.json.
Each record holds the request text, its category (FEASIBLE / INFEASIBLE), its request set (a label of the group of
families it was written with), its state-effect contract, and a reference SQL.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

CODE_DIR = Path(__file__).resolve().parent.parent
SCENARIOS_DIR = CODE_DIR / "scenarios"
REQUIRED_KEYS = {"req_id", "request_set", "category", "prompt", "contract", "reference_sql"}
CONTRACT_KEYS = {"expected_target_tables", "target_entities", "expected_affected_rows", "expected_final_state"}


# Requests removed from the dataset without deleting them. They live in excluded_requests/<family>/requests.json
# (and their harness test cases in test_cases.json there); excluded_requests/index.json lists family, req_id and the
# reason. load_requests() adds them back only with include_excluded=True or TXRULEBENCH_INCLUDE_EXCLUDED=1.
EXCLUDED_DIR = CODE_DIR / "excluded_requests"
EXCLUDED_FILE = EXCLUDED_DIR / "index.json"
EXCLUDED_REQUESTS = ({e["req_id"]: e for e in json.loads(EXCLUDED_FILE.read_text(encoding="utf-8"))}
                     if EXCLUDED_FILE.exists() else {})


def scenario_dir(family: str) -> Path:
    """Folder of a scenario family: scenarios/<family>."""
    return SCENARIOS_DIR / family


def load_requests(request_set: Optional[str] = None,
                  include_excluded: Optional[bool] = None) -> Dict[str, List[Dict[str, Any]]]:
    """
    Returns {scenario_family: [request, ...]} for all families, optionally filtered by request set.
    The excluded requests (EXCLUDED_REQUESTS) are added only with include_excluded=True or TXRULEBENCH_INCLUDE_EXCLUDED=1.
    Each request also exposes its contract as 'contract_override' (the key used by the runners).
    """
    if include_excluded is None:
        include_excluded = os.environ.get("TXRULEBENCH_INCLUDE_EXCLUDED") == "1"
    req_files = sorted(SCENARIOS_DIR.glob("*/requests.json"))
    if include_excluded:
        req_files += sorted(EXCLUDED_DIR.glob("*/requests.json"))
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
