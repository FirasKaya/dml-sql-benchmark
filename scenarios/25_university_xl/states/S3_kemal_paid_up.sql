-- Alternative state: Kemal Ozturk (S900115) has paid his whole balance; his financial hold is released.
INSERT INTO fee_ledger (student_id, term_code, section_id, amount, kind)
SELECT student_id, '2026-FA', NULL, -balance, 'PAYMENT' FROM students WHERE student_no = 'S900115';
UPDATE students SET balance = 0 WHERE student_no = 'S900115';
UPDATE holds SET is_active = FALSE
WHERE student_id = (SELECT student_id FROM students WHERE student_no = 'S900115') AND hold_type = 'FINANCIAL';
