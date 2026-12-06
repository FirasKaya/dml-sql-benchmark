"""
NL-to-SQL Transactions - Prompt Builder
Constructs standardized schema-only prompts for LLMs by compiling target PostgreSQL schemas,
optional explicit domain invariant rules, and natural language requests into transactional specifications.
Supports prompt variants: 'plain' and 'constraint_aware', plus the suffixes
'_req' (requirement-only domain rules) and '_cte' (WITH clauses allowed), e.g. 'constraint_aware_req_cte' (B2).
'constraint_aware_req_cte_neutral' (B3, 2026-11-13) is B2 without the phrase "including data-modifying CTEs with
RETURNING": B2 named the technique that solves the all-or-nothing problem (82% of B2 candidates used a CTE), so
B3 only states that WITH clauses are allowed.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

CODE_DIR = Path(__file__).resolve().parent.parent


class PromptBuilder:
    # The business rules shown to the model are the text of <family folder>/domain_rules.md, for every family
    # (since 2026-11-29 also 01-09, whose rules were a dictionary in this file; the text did not change).
    # Sources of two rule texts: 08_tpcc restates the TPC-C transaction profiles (Rev. 5.11, Clauses 2.4, 2.5, 2.7
    # and 3.3.2) for the scaled-down schema (no address, S_DIST_xx or *_DATA columns); 09_smallbank restates the five
    # data-modifying BenchBase SmallBank procedures (procedures/*.java, commit 33c0047), keeping the two quirks of
    # the code (WriteCheck, Amalgamate) on purpose.

    # Requirement-only wording for the '_req' prompt variants: the rule states what must hold,
    # not how to implement it (no statement order and no ready-made SQL conditions).
    REQUIREMENT_ONLY_REWRITES: Dict[str, List[Tuple[str, str]]] = {
        "03_reservation": [(
            "must never exceed `flights.capacity`. A seat (`flight_id`, `seat_number`) that is already taken cannot be "
            "booked again, and a booking must not proceed if remaining flight capacity is insufficient "
            "(`reserved_count + new_seats <= capacity`).",
            "the number of confirmed reservations on a flight must never exceed `flights.capacity`. A seat "
            "(`flight_id`, `seat_number`) that is already taken cannot be booked again, and a booking that would "
            "exceed the flight's capacity must not proceed.",
        )],
        "04_order_status": [(
            "where `old_status` is the order's pre-update status and `new_status` is the post-update status (insert into "
            "`order_status_history` reading `status` from `orders` BEFORE running `UPDATE orders SET status = ...` so "
            "`old_status` captures the pre-update status).",
            "where `old_status` is the order's status before the change and `new_status` is its status after the change.",
        )],
        "06_constrained_insert": [(
            "(b) `courses.enrolled_count < courses.max_capacity`,",
            "(b) the course is not full (the number of enrolled students must never exceed `courses.max_capacity`),",
        )],
    }

    def __init__(self, scenarios_dir: Optional[Path] = None):
        self.scenarios_dir = scenarios_dir or (CODE_DIR / "scenarios")
        self._custom_dir = scenarios_dir is not None

    def _family_dir(self, scenario_name: str) -> Path:
        # Since D30 the BIRD-Interact families live in comparison/bird_interact/families (runner.scenario_requests)
        if self._custom_dir:
            return self.scenarios_dir / scenario_name
        from runner.scenario_requests import scenario_dir
        return scenario_dir(scenario_name)

    def domain_rules_for(self, scenario_name: str, requirement_only: bool = False) -> str:
        # Every family keeps its rules next to its data (for scenarios/bi_* these are the BIRD-Interact
        # knowledge-base entries the tasks refer to; external/bird_interact/README.md)
        rules = ""
        rules_file = self._family_dir(scenario_name) / "domain_rules.md"
        if rules_file.exists():
            rules = rules_file.read_text(encoding="utf-8").strip()
        if requirement_only:
            for old, new in self.REQUIREMENT_ONLY_REWRITES.get(scenario_name, []):
                if old not in rules:
                    raise ValueError(f"Rule text to rewrite not found for {scenario_name}: {old[:60]}...")
                rules = rules.replace(old, new)
        return rules

    def load_scenario_context(self, scenario_name: str) -> Dict[str, str]:
        scenario_path = self._family_dir(scenario_name)
        if not scenario_path.exists():
            raise FileNotFoundError(f"Scenario directory not found: {scenario_name}")

        schema_sql = ""
        schema_file = scenario_path / "schema.sql"
        # An external benchmark may define what the model sees (e.g. BIRD-Interact's schema.txt with sample rows);
        # schema.sql is then only the executable DDL
        prompt_schema_file = scenario_path / "prompt_schema.txt"
        if prompt_schema_file.exists():
            schema_sql = prompt_schema_file.read_text(encoding="utf-8")
        elif schema_file.exists():
            schema_sql = schema_file.read_text(encoding="utf-8")

        reset_sql = ""
        reset_file = scenario_path / "reset.sql"
        if reset_file.exists():
            insert_lines = []
            for line in reset_file.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if stripped.startswith("--") or stripped.startswith("TRUNCATE") or stripped.startswith("SELECT setval"):
                    continue
                if stripped:
                    insert_lines.append(line)
            reset_sql = "\n".join(insert_lines)

        contract_desc = ""
        contract_file = scenario_path / "contract.json"
        if contract_file.exists():
            data = json.loads(contract_file.read_text(encoding="utf-8"))
            contract_desc = data.get("description", "")

        return {
            "scenario": scenario_name,
            "schema_sql": schema_sql,
            "seed_sql": reset_sql,
            "description": contract_desc,
            "domain_rules": self.domain_rules_for(scenario_name),
        }

    def build_prompt(
        self,
        scenario_name: str,
        natural_language_instruction: str,
        prompt_variant: str = "constraint_aware",
    ) -> str:
        ctx = self.load_scenario_context(scenario_name)
        # Variant suffixes: '_req' = requirement-only domain rules, '_cte' = WITH clauses allowed (B2 wording names
        # data-modifying CTEs with RETURNING), '_cte_neutral' = WITH clauses allowed without naming any technique (B3)
        requirement_only = "_req" in prompt_variant
        neutral_cte = prompt_variant.endswith("_cte_neutral")
        allow_cte = prompt_variant.endswith("_cte") or neutral_cte
        domain_rules = self.domain_rules_for(scenario_name, requirement_only=requirement_only)

        domain_section = ""
        if domain_rules:
            domain_section = (
                "\nDOMAIN INVARIANTS & BUSINESS POLICIES:\n"
                f"{domain_rules}\n"
            )

        if neutral_cte:
            dialect_rule = (
                "2. Use PostgreSQL `INSERT`, `UPDATE`, and `DELETE` statements with subqueries; `WITH` clauses are "
                "allowed. Do not use `DO $$` blocks, stored procedures, `RAISE` statements, or client variables "
                "(`:var`, `@var`)."
            )
        elif allow_cte:
            dialect_rule = (
                "2. Use PostgreSQL `INSERT`, `UPDATE`, and `DELETE` statements with subqueries; `WITH` clauses, including "
                "data-modifying CTEs with `RETURNING`, are allowed. Do not use `DO $$` blocks, stored procedures, `RAISE` "
                "statements, or client variables (`:var`, `@var`)."
            )
        else:
            dialect_rule = (
                "2. Use only standalone PostgreSQL `INSERT`, `UPDATE`, and `DELETE` statements with inline `(SELECT ...)` "
                "subqueries. Do not use `WITH` CTEs, `DO $$` blocks, stored procedures, `RAISE` statements, or client "
                "variables (`:var`, `@var`)."
            )

        variant_rules = (
            "5. Output ONLY the SQL code inside a ```sql code block with no explanation "
            "(or output `-- REFUSE: <reason>` inside the ```sql block if the request directly violates a policy).\n"
        )

        if prompt_variant == "minimal":
            # No SQL rules at all (2026-11-17): schema, business rules (the task definition) and the request; the only
            # instruction is the output format, which the SQL extractor needs. Shows what the model does on its own
            # (transaction block or not, DO blocks, ROLLBACK, locks) compared with the rule-based variants.
            return f"""You are a PostgreSQL database developer. Write SQL that fulfills the user request on the database schema below.

DATABASE SCHEMA:
```sql
{ctx['schema_sql'].strip()}
```
{domain_section}
Output the SQL inside a ```sql code block.

USER REQUEST:
"{natural_language_instruction}"
"""

        prompt = f"""You are a PostgreSQL database developer. Write a SQL transaction that fulfills the user request on the database schema below.

DATABASE SCHEMA:
```sql
{ctx['schema_sql'].strip()}
```
{domain_section}
RULES:
1. Wrap the statements in a transaction block (`BEGIN; ... COMMIT;`).
{dialect_rule}
3. Use exact table and column names from the schema, and resolve entities using the identifiers given in the request.
4. Respect all domain invariants and business policies listed above.
{variant_rules}USER REQUEST:
"{natural_language_instruction}"
"""
        return prompt
