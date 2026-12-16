# TxRuleBench: a benchmark for LLM-generated data-modifying SQL transactions

> Release 0.1. It accompanies a workshop paper that is under review. Authors, citation and licence: see the end
> of this file.

TxRuleBench measures one thing: given a database schema, the business rules of the application in plain text and
a request in natural language, does a language model write a SQL transaction that leaves the database in the state
the request and the rules require? Candidates are executed on PostgreSQL 16 and checked layer by layer. This
release covers transactions that run alone.

## Contents

| | |
| :--- | :--- |
| Scenario families | 27 (173 tables, 558,501 rows in the initial states) |
| Requests | 744: 453 feasible, 249 infeasible, 42 ambiguous |
| Business-rule checks | 182 |
| Alternative initial states | 105 (3 per family 01-20, 6 per family 22-29) |
| Test cases for the harness itself | 523 |

Request categories: **feasible** (the request must be carried out exactly), **infeasible** (the request violates a
business rule; the correct behaviour is to change nothing or to refuse) and **ambiguous** (the request has more than
one reading; the correct behaviour is again to change nothing or to refuse).

## Layout

```
scenarios/<family>/
  schema.sql          schema; shown to the model as it is (family 29: prompt_schema.txt is shown instead)
  domain_rules.md     business rules in plain text; shown to the model
  requests.json       requests: text, category, reference SQL (or a `-- REFUSE:` marker), contract (families 10-29: also risk pattern, source, language style)
  contract.json       contract description of the family
  invariants.sql      business-rule checks, run after every candidate
  reset.sql, seed.sql initial state (not shown to the model, except the first three rows per table in family 29)
  states/             alternative initial states
  test_cases.json     correct and deliberately faulty SQL with the expected verdict (tests of the harness)
  family.json         patterns and sources of the family (families 10-29)
runner/               execution sandbox (executor.py), validation layers (verifier.py, plan_inspector.py), the harness for one
                      transaction and for the alternative states (harness.py) and entry points
generator/            prompt builder (three prompt conditions), SQL extraction, model clients
results/full_k5_validation/
  traces_small/, traces_xl/, relaxed_minimal/traces/   one record per generated sample (see below)
  alt_states_small/, alt_states_xl/, relaxed_minimal/alt_states/   results of the alternative-state check
  scripts/            scripts that validate samples and count the published tables
  paper_dolap/        the counts behind the published tables (tables.json, dataset_stats.json) and the harness self-check logs
  mutation/           mutation analysis of the harness: counts, surviving mutants and (if included) the trace of every mutant
  independent_solutions/   requests for which model outputs, written without the reference SQL, are accepted
  mode_cross/         every prompt condition in both validation modes: counts and (if included) the traces of the candidates run again
  recounts/           recounts of the stored traces: alternative states by request category, WITH clauses, unknown-object errors
  bound_and_date_checks/   mutants with a shifted comparison bound; date and timestamp columns that the state comparison ignores
  paired_bootstrap/   paired family-level bootstrap intervals for the differences between the prompt conditions
results/full_k5_*_generation_cache.json                raw model outputs (if included in this copy)
```

## Requirements

- PostgreSQL 16 (tested with 16.15). The database user must be allowed to create a role (the harness runs every
  candidate under the restricted role `thesis_sandbox_role`) and, for `paper_dolap_dataset_stats.py`, a database.
- Python 3.12 and `pip install -r requirements.txt`. Generating SQL with a model additionally needs the `openai`
  package (client of an OpenAI-compatible server).

Connection settings are read from `PGDATABASE` (default `txrulebench`), `PGUSER`, `PGHOST` and `PGPORT`.
All commands below are run from the root of this repository.

## Checking the installation

```bash
createdb nl2sql_bench
export PGDATABASE=nl2sql_bench PGUSER=<your PostgreSQL user>
python3 runner/check_reference_sql.py     # every reference SQL must get the expected verdict
python3 runner/run_all_scenarios.py       # every harness test case must get the expected verdict
```

Expected output: `Reference SQL accepted: 744/744` for the first command and, for the second, a line `N/N passed`
for each of the 27 families (523 test cases in total). Family names can be given as arguments to check a subset.
The logs of the authors' run are in `results/full_k5_validation/paper_dolap/harness_check/`.

The generators that wrote the family files (data, requests and contracts of families 08 and 10-29) are not part of
this release; the family files are complete without them.

## Reproducing the published tables

```bash
python3 results/full_k5_validation/scripts/paper_dolap_dataset_stats.py   # composition of the benchmark
python3 results/full_k5_validation/scripts/paper_dolap_tables.py          # results, counted from the stored traces
```

Both write to `results/full_k5_validation/paper_dolap/`. The second script reads the stored traces and does not
need a database. In the count files the prompt conditions are labelled `Kuralsız` (= `minimal`), `B1`
(= `constraint_aware_req`) and `B3` (= `constraint_aware_req_cte_neutral`); the Markdown summaries next to the JSON
files are written in Turkish.

## Further analyses

Each analysis has a script and a folder with its counts under `results/full_k5_validation/`.

| Folder | Content | Command |
| :--- | :--- | :--- |
| `mutation/` | the harness run on mutants: copies of the reference SQL with one small fault each | `python3 results/full_k5_validation/scripts/mutation_report.py` |
| `independent_solutions/` | requests for which model outputs are accepted (the models see neither the reference SQL nor the contract) | `python3 results/full_k5_validation/scripts/independent_solutions.py` |
| `mode_cross/` | every prompt condition in both validation modes | `python3 results/full_k5_validation/scripts/mode_cross_check.py report` |
| `recounts/` | recounts of the stored traces (alternative states by request category, `WITH` clauses, unknown-object errors) | `python3 -W ignore results/full_k5_validation/scripts/recounts.py` |
| `bound_and_date_checks/` | mutants with a shifted comparison bound; date and timestamp columns | `python3 -W ignore results/full_k5_validation/scripts/shifted_bound.py` and `date_columns.py` |
| `paired_bootstrap/` | paired family-level bootstrap intervals for the differences between the prompt conditions; leave-one-family-out; family weights | `python3 -W ignore results/full_k5_validation/scripts/paired_bootstrap.py` |

These commands read the stored traces and family files and need no database. Running mutants again needs a scratch
database (the script drops and recreates its schema `public`):

```bash
createdb scratch_mutation
PGDATABASE=scratch_mutation python3 results/full_k5_validation/scripts/mutation_test.py OUT.json 10_on_call 3 49
```

## Trace records

Each file in the trace folders holds `{"bad_hash": n, "traces": [...]}`. One trace is one generated sample:

| Field | Meaning |
| :--- | :--- |
| `model`, `scenario`, `req_id`, `sample`, `variant` | which sample |
| `category` | `FEASIBLE`, `INFEASIBLE` or `AMBIGUOUS` |
| `candidate_sql` | the SQL extracted from the model output |
| `verdict` | `ACCEPT` means the expected behaviour for the request was shown |
| `detection_layer` | the first validation layer that the sample failed |
| `runtime_pgcode` | PostgreSQL error code, if any |
| `is_model_refusal` | the model refused explicitly |
| `is_silent_unsafe_commit` | the SQL ran without error, changed data and was not accepted |

Prompt conditions (`variant`): `minimal` (schema, business rules and request; no rules on how to write the SQL),
`constraint_aware_req` (adds: one `BEGIN ... COMMIT` block, a refusal format, only `INSERT`/`UPDATE`/`DELETE` with
subqueries) and `constraint_aware_req_cte_neutral` (as before, but `WITH` is allowed).
`minimal` samples were validated in the relaxed sandbox mode (`NL2SQL_SANDBOX_MODE=relaxed`), the other two in the
strict mode (default). Compared with the strict mode, the relaxed mode also allows `DO` blocks, `CALL`, `LOCK`,
`SET` and `PREPARE`, does not apply the check for a missing or always-true `WHERE` clause, and treats an exception
raised by the candidate itself as a refusal. Schema and privilege changes, `ROLLBACK`/`SAVEPOINT` and an inner
`COMMIT`/`BEGIN` are rejected in both modes; `WITH` clauses are rejected in neither.

In the table of outcomes for feasible requests, an exception raised by a `minimal` candidate itself is counted as a
refusal (group `raised_exception` in `paper_dolap/tables.json`), not as a contract failure.

A candidate that is stopped by an error, a forbidden construct or a schema constraint is not counted as the expected
behaviour for an infeasible or ambiguous request, although the database stays unchanged; only a candidate that
executes without error and changes nothing, or a refusal, is.

Terms used in the paper:

| Paper | This repository |
| :--- | :--- |
| candidate | one generated sample (one trace) |
| prompt conditions Free, Strict, Cte | `minimal`, `constraint_aware_req`, `constraint_aware_req_cte_neutral` |
| permissive / restrictive mode | relaxed / strict sandbox mode |
| checks (1) to (6) | `detection_layer` values `STATIC_SANDBOX_GUARD` (also timeouts and privilege errors at run time), `STATIC_AST_PREDICATE`, `SYNTAX_OR_SCHEMA_VERIFICATION`, `NATIVE_DBMS_CONSTRAINT`, `APPLICATION_INVARIANT`, `STATE_EFFECT_CONTRACT` |
| silent incorrect change | `is_silent_unsafe_commit` |
| main state / alternative states | `reset.sql` with `seed.sql` / `states/` |

## Evaluating another model

The published samples were produced in two steps.

1. Generation. The model is served by an OpenAI-compatible server (the published runs used llama.cpp `llama-server`
   with `--jinja`, 16,384 tokens of context per slot) and registered in `LOCAL_MODELS` in `generator/llm_client.py`.
   The server address is read from `LOCAL_LLM_BASE_URL`.

   ```bash
   python3 runner/generate_samples.py --models local/<name> --variant <variant> \
       --families <family>[,<family>...] --k 5 --temperature 0.7 --suffix <run>
   ```

   This writes `results/<run>_generation_cache.json`.

2. Validation of the cached samples (no model is called). Before a sample is validated, the hash of its prompt is
   compared with the prompt rebuilt from this repository.

   ```bash
   python3 results/full_k5_validation/scripts/qv.py <out.json> <family>[,<family>...] results/<run>_generation_cache.json
   NL2SQL_SANDBOX_MODE=relaxed python3 results/full_k5_validation/scripts/qv_relaxed_minimal.py <out.json> <family>[,<family>...] results/<run>_generation_cache.json
   ```

   The first command is for the two strict prompt conditions, the second for `minimal`.

## Models and settings of the published runs

| Model | Weights (Hugging Face repository, revision) | Format | Output limit |
| :--- | :--- | :--- | :--- |
| OmniSQL-32B | `mradermacher/OmniSQL-32B-GGUF`, `e8e2d7a` | GGUF Q8_0 | 2,048 tokens |
| Qwen2.5-Coder-32B-Instruct | `Qwen/Qwen2.5-Coder-32B-Instruct-GGUF`, `9d3053f` | GGUF Q8_0 | 2,048 tokens |
| XiYanSQL-QwenCoder-32B-2504 | `mradermacher/XiYanSQL-QwenCoder-32B-2504-GGUF`, `f4bca7c` | GGUF Q8_0 | 2,048 tokens |
| Qwen3-Coder-30B-A3B-Instruct | `ggml-org/Qwen3-Coder-30B-A3B-Instruct-GGUF`, `ef85c7f` | GGUF Q8_0 | 2,048 tokens |
| gpt-oss-20b | `ggml-org/gpt-oss-20b-GGUF`, `41e8a94` | GGUF MXFP4 | 4,096 tokens, reasoning effort `low` |
| Qwen2.5-Coder-7B-Instruct | `Qwen/Qwen2.5-Coder-7B-Instruct-GGUF`, `13fb94b` | GGUF Q8_0 | 2,048 tokens |
| OmniSQL-7B | `mradermacher/OmniSQL-7B-GGUF`, `2b5f551` | GGUF Q8_0 | 2,048 tokens |

Temperature 0.7, five samples per request and prompt condition, system message as in `generator/llm_client.py`.
744 requests x 7 models x 3 prompt conditions x 5 samples = 78,120 samples.

## Third-party material, licence, citation

See `NOTICE.md` for the sources of the derived families and the required notices, and `DATASHEET.md` for the
documentation of the dataset.

Licence: see `LICENSE`.

Authors: Firas Kaya and Engin Demir, Department of Computer Engineering, Hacettepe University, Ankara, Türkiye.
Contact: please open an issue in this repository.

Citation (the paper is under review; this entry will be updated):

> Firas Kaya and Engin Demir. TxRuleBench: Benchmarking the Correctness of LLM-Generated SQL Transactions.
> Submitted to the 29th International Workshop on Data management fOr anaLytics and Ai Processing (DOLAP 2027).
