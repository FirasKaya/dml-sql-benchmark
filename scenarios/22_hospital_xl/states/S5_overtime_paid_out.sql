-- Alternative state: all banked overtime has just been paid out (every account is 0).
INSERT INTO overtime_entries (doctor_id, week_no, hours, amount, kind)
SELECT doctor_id, NULL, -hours_due, -amount_due, 'PAYOUT' FROM overtime_accounts WHERE amount_due > 0 ORDER BY doctor_id;
UPDATE overtime_accounts SET hours_due = 0, amount_due = 0 WHERE amount_due > 0;
