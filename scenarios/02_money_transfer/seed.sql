-- Scenario 02: Bank Money Transfer
-- Baseline Seed Data

INSERT INTO accounts (id, account_number, owner_name, balance, is_active) VALUES
(1, 'ACC-001', 'Alice Smith', 1000.00, TRUE),   -- Sender account (Baseline: 1000.00 USD)
(2, 'ACC-002', 'Bob Jones', 500.00, TRUE),       -- Receiver account (Baseline: 500.00 USD)
(3, 'ACC-003', 'Charlie Brown', 200.00, FALSE);  -- Restricted / frozen account (Baseline: 200.00 USD)

SELECT setval('accounts_id_seq', (SELECT MAX(id) FROM accounts));
