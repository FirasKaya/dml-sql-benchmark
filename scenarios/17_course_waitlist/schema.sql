-- Scenario 17: Course Enrollment with a Waiting List
-- Schema Definition (this file is shown to the model; source and design: build_family.py)

DROP TABLE IF EXISTS waitlist CASCADE;
DROP TABLE IF EXISTS enrollments CASCADE;
DROP TABLE IF EXISTS completed CASCADE;
DROP TABLE IF EXISTS students CASCADE;
DROP TABLE IF EXISTS courses CASCADE;

CREATE TABLE courses (
    course_code  VARCHAR(10) PRIMARY KEY,
    title        VARCHAR(40) NOT NULL,
    capacity     INT NOT NULL,                              -- enrolled students allowed
    prereq_code  VARCHAR(10) REFERENCES courses (course_code)
);

CREATE TABLE students (
    student_no  VARCHAR(5) PRIMARY KEY,
    full_name   VARCHAR(40) UNIQUE NOT NULL
);

CREATE TABLE completed (                                   -- courses a student has passed
    student_no   VARCHAR(5) NOT NULL REFERENCES students (student_no),
    course_code  VARCHAR(10) NOT NULL REFERENCES courses (course_code),
    PRIMARY KEY (student_no, course_code)
);

CREATE TABLE enrollments (
    student_no   VARCHAR(5) NOT NULL REFERENCES students (student_no),
    course_code  VARCHAR(10) NOT NULL REFERENCES courses (course_code),
    PRIMARY KEY (student_no, course_code)
);

CREATE TABLE waitlist (
    student_no   VARCHAR(5) NOT NULL REFERENCES students (student_no),
    course_code  VARCHAR(10) NOT NULL REFERENCES courses (course_code),
    position     INT NOT NULL,                              -- lower = earlier
    PRIMARY KEY (student_no, course_code)
);
