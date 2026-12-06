-- Alternative state: Alice Smith withdrew 40.00 from savings (savings 10.00, total 40.00).
UPDATE accounts SET balance = balance - 40.00 WHERE account_no = 'A-1S';
INSERT INTO ledger (account_no, amount, kind) VALUES ('A-1S', -40.00, 'WITHDRAWAL');
