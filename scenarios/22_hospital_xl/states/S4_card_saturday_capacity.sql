-- Alternative state: both Cardiology day shifts of Saturday 14 March 2026 may take up to eight doctors.
UPDATE shifts SET max_staff = 8 WHERE dept_code = 'CARD' AND shift_date = DATE '2026-03-14' AND kind IN ('EARLY', 'LATE');
