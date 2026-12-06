-- State S3 (student suspended): Bob Jones is SUSPENDED and no longer enrolled in CS-101.
DELETE FROM enrollments WHERE student_id = 2 AND course_id = 1;
UPDATE courses SET enrolled_count = 1 WHERE course_code = 'CS-101';
UPDATE students SET status = 'SUSPENDED' WHERE student_number = 'B2101002';
