-- Scenario 28: Campus Card Wallets (SmallBank, large data set)
-- Schema Definition (this file is shown to the model; source and design: build_family.py)
-- The three tables of SmallBank (Alomari et al., ICDE 2008; BenchBase ddl-postgres.sql) renamed into a campus card
-- system: ACCOUNTS -> card_holders, SAVINGS -> savings_wallets, CHECKING -> spending_wallets.

DROP TABLE IF EXISTS spending_wallets CASCADE;
DROP TABLE IF EXISTS savings_wallets CASCADE;
DROP TABLE IF EXISTS card_holders CASCADE;

CREATE TABLE card_holders (
    student_no  INT PRIMARY KEY,                 -- e.g. 202300457 (enrolment year + sequence number)
    full_name   VARCHAR(60) NOT NULL             -- not unique
);
CREATE INDEX card_holders_name_idx ON card_holders (full_name);

CREATE TABLE savings_wallets (
    student_no  INT PRIMARY KEY REFERENCES card_holders (student_no),
    balance     NUMERIC(12, 2) NOT NULL          -- must never be negative (application rule)
);

CREATE TABLE spending_wallets (
    student_no  INT PRIMARY KEY REFERENCES card_holders (student_no),
    balance     NUMERIC(12, 2) NOT NULL          -- may be negative after a charge (overdraft)
);
