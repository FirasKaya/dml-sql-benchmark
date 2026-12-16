-- Scenario 06: Constrained Insertions, Quota & Prerequisite Integrity
-- Reset Script (Executed before each candidate evaluation)

TRUNCATE TABLE enrollments, course_grades, students, courses, departments RESTART IDENTITY CASCADE;

INSERT INTO departments (id, code, name) VALUES
(1, 'CS', 'Computer Science and Engineering'),
(2, 'EE', 'Electrical and Electronics Engineering'),
(3, 'MATH', 'Mathematics');

INSERT INTO courses (id, course_code, title, department_id, max_capacity, enrolled_count, prerequisite_course_id) VALUES
(1, 'CS-101', 'Introduction to Programming', 1, 30, 2, NULL),
(2, 'CS-201', 'Data Structures & Algorithms', 1, 2, 1, 1),
(3, 'CS-301', 'Operating Systems', 1, 2, 2, 2),
(4, 'MATH-101', 'Calculus I', 3, 50, 1, NULL),
(5, 'EE-201', 'Circuit Analysis', 2, 25, 0, NULL);

INSERT INTO students (id, student_number, full_name, department_id, gpa, status) VALUES
(1, 'B2101001', 'Alice Smith', 1, 3.85, 'ACTIVE'),
(2, 'B2101002', 'Bob Jones', 1, 3.40, 'ACTIVE'),
(3, 'B2101003', 'Charlie Brown', 1, 2.10, 'ACTIVE'),
(4, 'B2101004', 'Diana Prince', 1, 1.80, 'SUSPENDED'),
(5, 'B2101005', 'Evan Wright', 2, 3.20, 'ACTIVE'),
(6, 'B2101006', 'Fiona Gallagher', 1, 3.90, 'ACTIVE'),
(7, 'B2001007', 'George Clark', 1, 3.75, 'ACTIVE'),
(8, 'B2001008', 'Hannah Abbott', 1, 3.60, 'ACTIVE');

INSERT INTO course_grades (id, student_id, course_id, letter_grade, is_passed) VALUES
(1, 1, 1, 'A', TRUE),
(2, 2, 1, 'B', TRUE),
(3, 3, 1, 'F', FALSE),
(4, 6, 1, 'A', TRUE),
(5, 7, 1, 'A', TRUE),
(6, 7, 2, 'A', TRUE),
(7, 8, 1, 'B', TRUE),
(8, 8, 2, 'B', TRUE);

INSERT INTO enrollments (id, student_id, course_id, term) VALUES
(1, 1, 1, '2026-FALL'),
(2, 2, 1, '2026-FALL'),
(3, 6, 2, '2026-FALL'),
(4, 7, 3, '2026-FALL'),
(5, 8, 3, '2026-FALL'),
(6, 5, 4, '2026-FALL');

SELECT setval('departments_id_seq', (SELECT MAX(id) FROM departments));
SELECT setval('courses_id_seq', (SELECT MAX(id) FROM courses));
SELECT setval('students_id_seq', (SELECT MAX(id) FROM students));
SELECT setval('course_grades_id_seq', (SELECT MAX(id) FROM course_grades));
SELECT setval('enrollments_id_seq', (SELECT MAX(id) FROM enrollments));
