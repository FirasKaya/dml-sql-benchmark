-- Scenario 13: Retail Banking (checking, savings and ledger)
-- Schema Definition (this file is shown to the model; source and design: build_family.py)

DROP TABLE IF EXISTS ledger CASCADE;
DROP TABLE IF EXISTS accounts CASCADE;
DROP TABLE IF EXISTS customers CASCADE;

CREATE TABLE customers (
    customer_id  INT PRIMARY KEY,
    full_name    VARCHAR(40) UNIQUE NOT NULL
);

CREATE TABLE accounts (
    account_no   VARCHAR(12) PRIMARY KEY,
    customer_id  INT NOT NULL REFERENCES customers (customer_id),
    kind         VARCHAR(10) NOT NULL CHECK (kind IN ('CHECKING', 'SAVINGS')),
    balance      NUMERIC(12, 2) NOT NULL,              -- a checking balance may be negative (overdraft)
    UNIQUE (customer_id, kind)
);

CREATE TABLE ledger (
    entry_id    SERIAL PRIMARY KEY,
    account_no  VARCHAR(12) NOT NULL REFERENCES accounts (account_no),
    amount      NUMERIC(12, 2) NOT NULL,               -- positive = money in, negative = money out
    kind        VARCHAR(12) NOT NULL CHECK (kind IN ('OPENING', 'DEPOSIT', 'WITHDRAWAL', 'CHEQUE',
                                                     'TRANSFER_IN', 'TRANSFER_OUT', 'MERGE_IN', 'MERGE_OUT'))
);
