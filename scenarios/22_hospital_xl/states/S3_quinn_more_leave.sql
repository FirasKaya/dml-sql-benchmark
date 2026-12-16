-- Alternative state: Dr. Quinn Taylor (S90025) received 10 extra leave days (18 left): both of her leave requests fit.
UPDATE doctors SET leave_days_left = leave_days_left + 10 WHERE staff_no = 'S90025';
INSERT INTO leave_events (doctor_id, delta, reason, leave_id)
SELECT doctor_id, 10, 'BONUS', NULL FROM doctors WHERE staff_no = 'S90025';
