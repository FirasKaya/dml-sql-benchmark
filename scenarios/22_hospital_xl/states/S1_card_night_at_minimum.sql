-- Alternative state: Dr. Bob Jones (S90002) has already left the Cardiology night shift of 10 March 2026; the shift
-- has two doctors, its minimum.
INSERT INTO assignment_history (shift_id, doctor_id, action, reason)
SELECT a.shift_id, a.doctor_id, 'OFF', 'DROP'
FROM assignments a JOIN shifts s ON s.shift_id = a.shift_id JOIN doctors d ON d.doctor_id = a.doctor_id
WHERE s.dept_code = 'CARD' AND s.shift_date = DATE '2026-03-10' AND s.kind = 'NIGHT' AND d.staff_no = 'S90002';
DELETE FROM assignments a USING shifts s, doctors d
WHERE s.shift_id = a.shift_id AND d.doctor_id = a.doctor_id
  AND s.dept_code = 'CARD' AND s.shift_date = DATE '2026-03-10' AND s.kind = 'NIGHT' AND d.staff_no = 'S90002';
