-- Alternative state: Dave Brown deposited 100.00 (checking 115.00).
UPDATE accounts SET balance = balance + 100.00 WHERE account_no = 'D-4C';
INSERT INTO ledger (account_no, amount, kind) VALUES ('D-4C', 100.00, 'DEPOSIT');
