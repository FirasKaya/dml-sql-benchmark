-- Alternative state: Bob Jones is overdrawn (checking -10.00, total 10.00).
UPDATE accounts SET balance = balance - 110.00 WHERE account_no = 'B-2C';
INSERT INTO ledger (account_no, amount, kind) VALUES ('B-2C', -110.00, 'CHEQUE');
