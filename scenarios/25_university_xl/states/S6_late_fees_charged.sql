-- Alternative state: the Fall 2026 late-fee run has already been done (the same statement as UX-R13), so it
-- cannot run again; balances, ledger and financial holds are consistent.
WITH t AS (
    SELECT term_code FROM terms
    WHERE is_open AND NOT EXISTS (SELECT 1 FROM fee_ledger f WHERE f.term_code = terms.term_code AND f.kind = 'LATE_FEE')
),
due AS (
    SELECT s.student_id, round(s.balance * 0.02, 2) AS fee, s.balance + round(s.balance * 0.02, 2) AS new_balance
    FROM students s WHERE s.status = 'ACTIVE' AND s.balance >= 500.00 AND EXISTS (SELECT 1 FROM t)
),
f AS (
    INSERT INTO fee_ledger (student_id, term_code, section_id, amount, kind)
    SELECT due.student_id, t.term_code, NULL, due.fee, 'LATE_FEE' FROM due, t ORDER BY due.student_id
),
b AS (UPDATE students s SET balance = s.balance + due.fee FROM due WHERE s.student_id = due.student_id)
INSERT INTO holds (student_id, hold_type, is_active)
SELECT student_id, 'FINANCIAL', TRUE FROM due WHERE new_balance > 2500.00
ON CONFLICT (student_id, hold_type) DO UPDATE SET is_active = TRUE;
