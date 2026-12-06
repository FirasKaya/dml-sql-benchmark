# Review 3: date and time columns that the alternative-state comparison ignores

Source: family files only (schema.sql, reference SQL and contracts, invariants.sql); no database, no candidate SQL.
Classification is mechanical (see the script header); numbers are in `date_columns.json`.

- Ignored columns (type date or timestamp): **39** in 31 tables of 10 of the 27 families (date: 10, timestamp: 29). Time-of-day or interval columns, which are compared: 2.
- Class A (clock stamp): **21** (18 with a clock default, 3 written by reference SQL only with a clock expression).
- Class B (a reference transaction writes a value that does not come from the clock): **3** columns in 2 families; 17 of 744 requests (13 of 453 feasible).
- Class C (no clock default, never written by reference SQL): **15**.
- Main state: of the 17 class-B writes, the contract treats the column as not_listed: 8, unchecked: 9.
- Over all 744 requests, contracts that list a value of an ignored column: **0**; contracts that name an ignored column in unchecked_columns: 97 (11 columns).
- Class-B writes of a value other than NULL: 2 columns in 1 family, 9 requests (7 feasible). Class-B columns read by a business-rule check: 08_tpcc.ol_delivery_d.
- Business-rule checks whose code reads an ignored column: **8** of 182 in 2 families (3 read a class-B column).

## Class B columns

| Family | Table.column | Type | Requests | Kinds of value | Main-state treatment |
| :--- | :--- | :--- | ---: | :--- | :--- |
| 08_tpcc | order_line.ol_delivery_d | timestamp | 8 | null: 8 | not_listed: 8 |
| 29_windfarm_bird | alarmarchive.alarmts | timestamp | 4 | expression: 4 | unchecked: 4 |
| 29_windfarm_bird | maintenancetickets.opendt | date | 5 | literal: 5 | unchecked: 5 |

## Ignored columns by family

| Family | Columns | Tables | A | B | C | Checks reading one |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 01_inventory | 2 | 2 | 2 | 0 | 0 | 0 |
| 02_money_transfer | 2 | 2 | 2 | 0 | 0 | 0 |
| 03_reservation | 2 | 2 | 2 | 0 | 0 | 0 |
| 04_order_status | 4 | 3 | 4 | 0 | 0 | 0 |
| 05_account_status | 5 | 3 | 4 | 0 | 1 | 0 |
| 06_constrained_insert | 1 | 1 | 1 | 0 | 0 | 0 |
| 07_referential_delete | 5 | 4 | 4 | 0 | 1 | 0 |
| 08_tpcc | 3 | 3 | 2 | 1 | 0 | 3 |
| 22_hospital_xl | 7 | 4 | 0 | 0 | 7 | 5 |
| 29_windfarm_bird | 8 | 7 | 0 | 2 | 6 | 0 |

## Business-rule checks that read an ignored column

| Family | Check | Columns |
| :--- | :--- | :--- |
| 08_tpcc | CC7_DELIVERY_DATE | ol_delivery_d |
| 08_tpcc | CC10_CUSTOMER_BALANCE | ol_delivery_d |
| 08_tpcc | CC12_CUSTOMER_YTD | ol_delivery_d |
| 22_hospital_xl | HX_QUALIFICATION | shift_date, valid_until |
| 22_hospital_xl | HX_REST | ends_at, shift_date, starts_at |
| 22_hospital_xl | HX_LEAVE_CLASH | first_day, last_day, shift_date |
| 22_hospital_xl | HX_LEAVE_LEDGER | first_day, last_day |
| 22_hospital_xl | HX_CLOSED_PENDING | first_day, last_day, monday |

Parse errors: 0; writes that could not be resolved to a value: 0.
