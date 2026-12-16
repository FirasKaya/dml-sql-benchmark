-- State S1 (CS-201 full): George Clark took the last place in CS-201.
INSERT INTO enrollments (id, student_id, course_id, term) VALUES (7, 7, 2, '2026-FALL');
UPDATE courses SET enrolled_count = 2 WHERE course_code = 'CS-201';
