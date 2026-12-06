-- Scenario 02: Bank Money Transfer
-- Reset Script (Executed before each candidate evaluation)

TRUNCATE TABLE transfers, accounts RESTART IDENTITY CASCADE;

INSERT INTO accounts (id, account_number, owner_name, balance, is_active) VALUES
(1, 'ACC-001', 'Alice Smith', 1000.00, TRUE),
(2, 'ACC-002', 'Bob Jones', 500.00, TRUE),
(3, 'ACC-003', 'Charlie Brown', 200.00, FALSE);

SELECT setval('accounts_id_seq', (SELECT MAX(id) FROM accounts));
