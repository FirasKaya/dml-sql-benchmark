-- Alternative state: Zeynep Arslan's advising hold is released; she is first on the full DS201-01 waiting list and
-- becomes the one promoted when a seat frees up.
UPDATE holds SET is_active = FALSE
WHERE student_id = (SELECT student_id FROM students WHERE student_no = 'S900110') AND hold_type = 'ADVISING';
