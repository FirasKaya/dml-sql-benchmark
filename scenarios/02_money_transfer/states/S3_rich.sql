-- State S3 (high balances): ACC-001 and ACC-002 each hold 5000.00.
UPDATE accounts SET balance = 5000.00 WHERE account_number IN ('ACC-001', 'ACC-002');
