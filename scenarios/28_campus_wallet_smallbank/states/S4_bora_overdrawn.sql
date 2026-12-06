-- Alternative state: Bora Yildiz (202105834) is overdrawn by 30.00 (merging moves a negative sum).
UPDATE spending_wallets SET balance = -30.00 WHERE student_no = 202105834;
