# Notices

## Families derived from the TPC-C Benchmark

Families `08_tpcc` and `27_distribution_tpcc` are derived from the TPC Benchmark C (TPC-C) Standard Specification,
Revision 5.11. Family `12_wholesale` uses a simplified form of the same transaction profiles, and families
`11_job_queue`, `17_course_waitlist`, `18_order_fulfillment`, `23_job_queue_xl` and `25_university_xl` adapt
single clauses (see the `source` notes in their `family.json` and `requests.json`).
The strings `tpcc` in folder and file names are identifiers of these derived families only.

Disclaimer required by the TPC Policies (Version 6.20, Clause 8.1.5): This workload is derived from the TPC-C
Benchmark and is not comparable to published TPC-C Benchmark results, as this implementation does not comply with
all requirements of the TPC-C Benchmark.

Source document: TPC Benchmark C Standard Specification, Revision 5.11, February 2010, © 2010 Transaction
Processing Performance Council (https://www.tpc.org/tpcc/). The families restate table and column names,
transaction profiles and consistency conditions of that specification; the specification's legal notice permits
copying of all or part of the document provided that the TPC copyright notice, the title of the publication and
its date appear and notice is given that copying is by permission of the Transaction Processing Performance
Council.

Deviations from the specification:

- Family `08_tpcc`: scaled-down population (2 warehouses, 2 districts per warehouse, 4 customers per district,
  10 items); several columns omitted; only the three data-modifying transactions (New-Order, Payment, Delivery);
  the details are listed in `scenarios/08_tpcc/README.md`.
- Family `27_distribution_tpcc`: the tables and columns are renamed into another domain; integer business days
  replace timestamps.
- In both families the transactions are requested in natural language and written by a language model. No
  throughput or price/performance metric is measured, and no TPC metric is reported.

TPC, TPC Benchmark and TPC-C are trademarks of the Transaction Processing Performance Council.

## Families derived from SmallBank

Families `13_banking` and `28_campus_wallet_smallbank` are derived from the SmallBank benchmark (Mohammad Alomari,
Michael Cahill, Alan Fekete and Uwe Röhm, "The Cost of Serializability on Platforms That Use Snapshot Isolation",
ICDE 2008). The three tables of family 28 follow the SmallBank schema distributed with BenchBase
(https://github.com/cmu-db/benchbase, Apache License 2.0), with the tables and columns renamed. No BenchBase source
file is included in this repository.

## Family 29

Family `29_windfarm_bird` follows the style of the BIRD-INTERACT databases (a knowledge base of named definitions,
abbreviated column names). Its schema, data, knowledge base and requests were written for this benchmark; nothing is
taken from the BIRD-INTERACT data or its ground truth.

## Other sources

The sources of individual families and requests (published examples of isolation anomalies and application-level
integrity violations) are recorded in the `family.json` file of each family and in the `source` field of each
request.
