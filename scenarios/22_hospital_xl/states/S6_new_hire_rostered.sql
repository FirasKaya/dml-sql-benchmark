-- Alternative state: the new hire Dr. Zeynep Kaya (S90036) already works the Cardiology late shift of Monday
-- 16 March 2026, so she is no longer the least-loaded cardiologist of week 11.
INSERT INTO assignments (shift_id, doctor_id)
SELECT s.shift_id, d.doctor_id FROM shifts s, doctors d
WHERE s.dept_code = 'CARD' AND s.shift_date = DATE '2026-03-16' AND s.kind = 'LATE' AND d.staff_no = 'S90036';
INSERT INTO assignment_history (shift_id, doctor_id, action, reason)
SELECT s.shift_id, d.doctor_id, 'ON', 'ROSTER' FROM shifts s, doctors d
WHERE s.dept_code = 'CARD' AND s.shift_date = DATE '2026-03-16' AND s.kind = 'LATE' AND d.staff_no = 'S90036';
