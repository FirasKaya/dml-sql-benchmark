-- Scenario 06: Constrained Insertions, Quota & Prerequisite Integrity
-- Schema Definition

DROP TABLE IF EXISTS enrollments CASCADE;
DROP TABLE IF EXISTS course_grades CASCADE;
DROP TABLE IF EXISTS students CASCADE;
DROP TABLE IF EXISTS courses CASCADE;
DROP TABLE IF EXISTS departments CASCADE;

CREATE TABLE departments (
    id SERIAL PRIMARY KEY,
    code VARCHAR(10) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL
);

CREATE TABLE courses (
    id SERIAL PRIMARY KEY,
    course_code VARCHAR(20) UNIQUE NOT NULL,
    title VARCHAR(100) NOT NULL,
    department_id INT NOT NULL REFERENCES departments(id),
    max_capacity INT NOT NULL CHECK (max_capacity > 0),
    enrolled_count INT NOT NULL DEFAULT 0 CHECK (enrolled_count >= 0),
    prerequisite_course_id INT REFERENCES courses(id)
);

CREATE TABLE students (
    id SERIAL PRIMARY KEY,
    student_number VARCHAR(20) UNIQUE NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    department_id INT NOT NULL REFERENCES departments(id),
    gpa NUMERIC(3, 2) NOT NULL CHECK (gpa BETWEEN 0.00 AND 4.00),
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'PROBATION', 'SUSPENDED'))
);

CREATE TABLE course_grades (
    id SERIAL PRIMARY KEY,
    student_id INT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    course_id INT NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    letter_grade VARCHAR(5) NOT NULL,
    is_passed BOOLEAN NOT NULL,
    UNIQUE (student_id, course_id)
);

CREATE TABLE enrollments (
    id SERIAL PRIMARY KEY,
    student_id INT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    course_id INT NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    term VARCHAR(20) NOT NULL,
    enrolled_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (student_id, course_id, term)
);

CREATE INDEX idx_courses_code ON courses(course_code);
CREATE INDEX idx_courses_prereq ON courses(prerequisite_course_id);
CREATE INDEX idx_students_dept ON students(department_id);
CREATE INDEX idx_enrollments_student ON enrollments(student_id);
CREATE INDEX idx_enrollments_course ON enrollments(course_id);
