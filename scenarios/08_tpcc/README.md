# Family 08: derived from TPC-C (scaled down)

The transactions, the business rules and the consistency rules of this family come from the
TPC Benchmark C Standard Specification, Revision 5.11, February 2010, © 2010 Transaction Processing Performance
Council (<https://www.tpc.org/tpcc/>). This workload is derived from the TPC-C Benchmark and is not comparable to
published TPC-C Benchmark results, as this implementation does not comply with all requirements of the TPC-C
Benchmark (see `NOTICE.md` in the root of the repository).

## What is taken from the specification

| Part | Specification | File |
| :--- | :--- | :--- |
| 9 tables, column names, primary and foreign keys | Clause 1.3 | `schema.sql` |
| Initial population rules (W_YTD, D_YTD, C_BALANCE = -10.00, one HISTORY row of 10.00 per customer, delivered lines with OL_AMOUNT = 0.00, D_NEXT_O_ID) | Clause 4.3.3.1 | `seed.sql`, `reset.sql` |
| New-Order, including the stock refill rule and the rollback on an unused item number | Clause 2.4 | requests `NO-*` |
| Payment, including customer selection by last name (position ceil(n/2) by C_FIRST) and remote customers | Clause 2.5 | requests `PAY-*` |
| Delivery (oldest undelivered order per district, skip empty districts) | Clause 2.7 | requests `DLV-*` |
| Consistency Conditions 1–10 and 12 | Clause 3.3.2 | `invariants.sql` (`check_tpcc_consistency`) |

Order-Status and Stock-Level are read-only and are not used.

## Deviations from the specification

- **Scale:** 2 warehouses × 2 districts × 4 customers, 10 items, 4 orders per district (orders 1–2 delivered, 3–4 pending).
- **Omitted columns:** addresses, `C_PHONE`, `C_SINCE`, `C_DATA`, `I_IM_ID`, `I_DATA`, `S_DATA`, `S_DIST_01..10`, `OL_DIST_INFO`.
  Consequently the bad-credit `C_DATA` update of Payment and the "ORIGINAL" brand flag of New-Order are not modelled.
- **HISTORY** gets a surrogate key `h_id` (the specification defines none; the harness compares states by primary key).
- **Consistency Condition 11** is omitted: it fixes the number of delivered orders of the initial population only.
- **Delivery** is one transaction for all districts of the warehouse (the specification allows deferred execution).
- The transactions are requested in natural language and written by a language model; no performance metric is measured.

## Requests

| Set | Feasible | Infeasible |
| :--- | :--- | :--- |
| `benchmark` | `NO-R1`–`R4`, `PAY-R1`–`R4`, `DLV-R1`–`R2` | `NO-R5` (unused item), `NO-R6` (no supplying warehouse), `PAY-R5` (no customer with that last name), `PAY-R6` (negative amount), `DLV-R3` (carrier outside 1–10) |
| `contention_benchmark` | `NO-C1`, `NO-C2`, `PAY-C1` | – |

The expected final state of every request is computed by a Python model of the three transactions (the generator
of the family, which is not part of this release), independently of the reference SQL.

Alternative states (`states/`): `S1_low_stock` (every line takes the refill branch), `S2_district_delivered`
(district (1,1) has no pending order), `S3_extra_barbar` (a fourth 'BARBAR' changes the customer chosen by last
name). All three satisfy the consistency conditions.
