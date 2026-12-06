-- Alternative state: Can Aydin (202006082) received 100.00 on his spending wallet (no fees).
UPDATE spending_wallets SET balance = balance + 100.00 WHERE student_no = 202006082;
