# Shifted comparison bounds (operator ROR): why only 24.7% are rejected

Recount from the stored mutation traces; no database run. Script: `scripts/review3_shifted_bound.py`; numbers: `shifted_bound.json`.

- The operator replaces one comparison operator of a reference transaction (`>=` by `>`, `<=` by `<`, and back). 530 such mutants of feasible requests were validated; all ran without an error. The harness rejects 131 (24.7%): 111 in the initial state and 20 only in an alternative state. 399 leave the same database as the reference in every tested state.
- Such a mutant differs from the reference only when a row that reaches the comparison has both sides exactly equal. A surviving mutant therefore means: in none of the tested states is a row of this request exactly on this bound (or the difference is hidden by another condition).
- Bounds per transaction: the 305 reference transactions with such a comparison contain 749 of them (median 1, mean 2.5, largest 31); at most three per request were tested (69 requests have more).
- Initial state: 111 of the 530 mutated comparisons (20.9%) are rejected there, in 97 of 305 requests (31.8%). Only for these does the initial state hold a row exactly on the mutated bound whose outcome the operator decides. Of the 291 comparisons that include equality (`>=`, `<=`), 68 (23.4%) are rejected in the initial state.
- Per request: in 111 of 305 requests (36.4%) at least one shifted bound is rejected in some state; in 65 (21.3%) every tested one.
- Alternative states: of the 419 mutants accepted in the initial state, 20 (4.8%) are rejected in an alternative state (3.8% of the 530). A family has 3 or 6 alternative states for all its requests; 10 states in 8 families reject at least one of these mutants.
- Date and time: 44 mutated comparisons are between dates or times (0 use the current time); 0 are rejected, so no tested state holds a row exactly on such a bound.
- Reading: the initial state places a row exactly on the bound for about a fifth of the mutated comparisons; for the others, no tested state holds such a row in a way that changes the outcome, so both operators give the same database there.

## By direction of the change

| | Mutants | Rejected, initial state | Rejected, only alternative state | Survived | Rejected |
|---|---|---|---|---|---|
| `>=` to `>`, `<=` to `<` | 291 | 68 | 9 | 214 | 77/291 (26.5%) |
| `>` to `>=`, `<` to `<=` | 239 | 43 | 11 | 185 | 54/239 (22.6%) |

## By clause

| | Mutants | Rejected, initial state | Rejected, only alternative state | Survived | Rejected |
|---|---|---|---|---|---|
| CASE branch (WHEN) | 68 | 13 | 3 | 52 | 16/68 (23.5%) |
| other | 1 | 1 | 0 | 0 | 1/1 (100.0%) |
| row condition (WHERE, ON, HAVING) | 461 | 97 | 17 | 347 | 114/461 (24.7%) |

## By operands

| | Mutants | Rejected, initial state | Rejected, only alternative state | Survived | Rejected |
|---|---|---|---|---|---|
| date or time values | 44 | 0 | 0 | 44 | 0/44 (0.0%) |
| columns, expressions or aggregates on both sides | 338 | 71 | 13 | 254 | 84/338 (24.9%) |
| a bare number that occurs in the request text | 66 | 15 | 5 | 46 | 20/66 (30.3%) |
| a bare number that does not (a constant of the rules) | 82 | 25 | 2 | 55 | 27/82 (32.9%) |

## By family

24 families have such mutants; the rejected share lies between 0.0% and 100.0%; families with none rejected: 08_tpcc, 12_wholesale, 13_banking, 20_project_ops.

| | Mutants | Rejected, initial state | Rejected, only alternative state | Survived | Rejected |
|---|---|---|---|---|---|
| 01_inventory | 10 | 4 | 2 | 4 | 6/10 (60.0%) |
| 02_money_transfer | 10 | 1 | 0 | 9 | 1/10 (10.0%) |
| 03_reservation | 5 | 2 | 0 | 3 | 2/5 (40.0%) |
| 06_constrained_insert | 7 | 0 | 2 | 5 | 2/7 (28.6%) |
| 08_tpcc | 6 | 0 | 0 | 6 | 0/6 (0.0%) |
| 10_on_call | 8 | 3 | 1 | 4 | 4/8 (50.0%) |
| 11_job_queue | 9 | 5 | 0 | 4 | 5/9 (55.6%) |
| 12_wholesale | 4 | 0 | 0 | 4 | 0/4 (0.0%) |
| 13_banking | 8 | 0 | 0 | 8 | 0/8 (0.0%) |
| 14_gift_cards | 18 | 2 | 2 | 14 | 4/18 (22.2%) |
| 15_room_booking | 14 | 2 | 0 | 12 | 2/14 (14.3%) |
| 16_room_booking_u | 14 | 2 | 0 | 12 | 2/14 (14.3%) |
| 17_course_waitlist | 10 | 4 | 6 | 0 | 10/10 (100.0%) |
| 18_order_fulfillment | 2 | 2 | 0 | 0 | 2/2 (100.0%) |
| 19_account_security | 3 | 1 | 0 | 2 | 1/3 (33.3%) |
| 20_project_ops | 2 | 0 | 0 | 2 | 0/2 (0.0%) |
| 22_hospital_xl | 66 | 11 | 0 | 55 | 11/66 (16.7%) |
| 23_job_queue_xl | 55 | 17 | 0 | 38 | 17/55 (30.9%) |
| 24_ecommerce_xl | 58 | 5 | 1 | 52 | 6/58 (10.3%) |
| 25_university_xl | 101 | 17 | 0 | 84 | 17/101 (16.8%) |
| 26_portfolio_xl | 27 | 4 | 0 | 23 | 4/27 (14.8%) |
| 27_distribution_tpcc | 13 | 2 | 0 | 11 | 2/13 (15.4%) |
| 28_campus_wallet_smallbank | 27 | 4 | 3 | 20 | 7/27 (25.9%) |
| 29_windfarm_bird | 53 | 23 | 3 | 27 | 26/53 (49.1%) |

## Not decided by this recount

- Whether a surviving mutant is equivalent in every possible database state (for example a strict comparison of a column that a CHECK constraint keeps positive with 0) or a fault that no tested state exposes.
- Which alternative state was written for which rule threshold: the state files state their purpose only in a comment, so 'a state placed exactly on the threshold of this comparison' cannot be counted.
- Refusal guard versus data-modifying statement: the references are guarded statements (the condition is in the WHERE clause of the write or of a CTE that feeds it); the split by clause (row condition / CASE branch) is the nearest property that can be read from the text.
