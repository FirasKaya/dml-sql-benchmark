-- State S2 (prerequisite failed): Alice Smith failed CS-101.
UPDATE course_grades SET letter_grade = 'F', is_passed = FALSE WHERE student_id = 1 AND course_id = 1;
