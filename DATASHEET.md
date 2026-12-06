# Datasheet for TxRuleBench

The headings follow "Datasheets for Datasets" (Gebru et al., Communications of the ACM, 2021). Counts refer to
release 0.1 and can be recomputed with `results/full_k5_validation/scripts/paper_dolap_dataset_stats.py`.

## Motivation

- **Purpose.** To measure whether SQL transactions written by language models from natural-language requests leave
  a relational database in the state that the request and the business rules of the application require.
  Existing text-to-SQL benchmarks mostly evaluate read-only queries.
- **Creators and funding.** Firas Kaya and Engin Demir, Department of Computer Engineering, Hacettepe University,
  Ankara, Türkiye. The outputs of the models were generated partly on the resources of TUBITAK ULAKBIM, High
  Performance and Grid Computing Center (TRUBA).

## Composition

- **Instances.** 744 requests in 27 scenario families. A family consists of a PostgreSQL schema, an initial database
  state, business rules in plain text, business-rule checks in SQL, alternative initial states and test cases for
  the validation harness. A request consists of its text, its category, a reference answer and a contract that
  describes the allowed change of the database. The reference answer is an SQL transaction for 689 requests and a
  refusal marker (`-- REFUSE: ...`) for 55 infeasible or ambiguous requests.
- **Counts.** 173 tables; 558,501 rows in the initial states; 453 feasible, 249 infeasible and 42 ambiguous
  requests; 182 business-rule checks; 105 alternative initial states; 523 harness test cases.
- **Groups.** Seven small families that each isolate one risk (01-07); one small family derived from TPC-C (08);
  eleven families designed around twelve risk patterns (10-20); five large versions of these (22-26); three families
  that follow the structure of published benchmarks with scaled-down data (27-29).
- **Labels.** Category, contract and reference SQL of every request; for families 10-29 also risk pattern, source
  and language style.
- **Data.** All rows are synthetic. Names of persons and organisations are invented; e-mail addresses use the
  reserved domain `example.com`. The data contain no personal or confidential information.
- **Language.** Requests and business rules are in English.
- **Recommended splits.** None. The benchmark is intended for evaluation only.

## Collection process

- **How it was created.** The schemas, data generators, requests, reference SQL, contracts and business-rule checks
  were written by the authors.
- **Sources.** Five families are derived from published benchmarks (TPC-C, SmallBank), six from published examples
  of isolation anomalies and application-level integrity violations, sixteen were designed for this benchmark; see
  `NOTICE.md` and the `family.json` files.
- **Design rules.** The rows that requests use are placed at the boundary of the rules (last item in stock, exactly
  sufficient balance); the bulk data of the large families are random. Target shares per family of about 60%
  feasible, 30% infeasible and 10% ambiguous requests. Three language styles (families 10-29). No SQL keywords or
  function names in the request text; a few composite requests ask for a single transaction or name a column.
  In 20 families the contract of every request is derived from a Python model of the rules, and the separately
  written reference SQL must be accepted against it.
- **Removed after the generation run.** Two families without business-rule checks (09 and 21, not part of this
  release) and two requests; the two requests are kept, with the reasons, in `excluded_requests/`.
- **Validation.** Every reference SQL obtains the expected verdict of the harness (744 of 744). The harness itself
  obtains the expected verdict on 523 test cases (correct and deliberately faulty SQL). Logs:
  `results/full_k5_validation/paper_dolap/harness_check/`. Further automatic analyses (mutants of the reference
  SQL, model outputs accepted per request) are listed in `README.md`, "Further analyses".

## Preprocessing

None.

## Uses

- **Used for.** The preliminary results of the accompanying paper (see `README.md`).
- **Suitable for.** Evaluating models or systems that write data-modifying SQL for PostgreSQL; studying which
  validation layer catches which kind of error.

## Distribution and maintenance

- **Licence.** Code: MIT. Data (scenario families, prompts, model outputs, traces): CC BY 4.0. Third-party parts keep their own terms (`NOTICE.md`).
- **Hosting, contact, update policy.** The benchmark is hosted in this repository; issues opened in the repository
  are the contact channel. Corrections are published as new tagged releases with a change note; the release that a
  paper used keeps its tag, so that its numbers stay reproducible.
- **Third-party restrictions.** See `NOTICE.md`.
