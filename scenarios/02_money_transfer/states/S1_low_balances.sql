-- State S1 (low balances): ACC-001 holds 150.00 and ACC-002 holds 10.00.
UPDATE accounts SET balance = 150.00 WHERE account_number = 'ACC-001';
UPDATE accounts SET balance = 10.00 WHERE account_number = 'ACC-002';
