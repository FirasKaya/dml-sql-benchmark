-- Scenario 25: University Course Registration with Waiting Lists (large data set)
-- Schema Definition (this file is shown to the model; source and design: build_family.py)

DROP TABLE IF EXISTS grade_changes CASCADE;
DROP TABLE IF EXISTS fee_ledger CASCADE;
DROP TABLE IF EXISTS holds CASCADE;
DROP TABLE IF EXISTS waitlist CASCADE;
DROP TABLE IF EXISTS enrollments CASCADE;
DROP TABLE IF EXISTS sections CASCADE;
DROP TABLE IF EXISTS students CASCADE;
DROP TABLE IF EXISTS time_slots CASCADE;
DROP TABLE IF EXISTS rooms CASCADE;
DROP TABLE IF EXISTS terms CASCADE;
DROP TABLE IF EXISTS prerequisites CASCADE;
DROP TABLE IF EXISTS courses CASCADE;
DROP TABLE IF EXISTS grade_scale CASCADE;
DROP TABLE IF EXISTS programs CASCADE;

CREATE TABLE programs (
    program_code  VARCHAR(6) PRIMARY KEY,
    name          VARCHAR(40) NOT NULL,
    credit_fee    NUMERIC(8, 2) NOT NULL                -- tuition per credit
);

CREATE TABLE grade_scale (
    grade   VARCHAR(2) PRIMARY KEY,                     -- letter grade
    points  NUMERIC(3, 2) NOT NULL                      -- grade points (A = 4.00 ... F = 0.00)
);

CREATE TABLE courses (
    course_code  VARCHAR(8) PRIMARY KEY,
    title        VARCHAR(60) NOT NULL,
    dept         VARCHAR(6) NOT NULL,
    credits      INT NOT NULL
);

CREATE TABLE prerequisites (
    course_code  VARCHAR(8) NOT NULL REFERENCES courses (course_code),
    prereq_code  VARCHAR(8) NOT NULL REFERENCES courses (course_code),
    min_grade    VARCHAR(2) NOT NULL REFERENCES grade_scale (grade),   -- lowest acceptable grade in the prerequisite
    PRIMARY KEY (course_code, prereq_code)
);

CREATE TABLE terms (
    term_code    VARCHAR(8) PRIMARY KEY,                -- e.g. '2026-FA'
    name         VARCHAR(20) NOT NULL,
    is_open      BOOLEAN NOT NULL,                      -- open for registration (at most one term)
    refund_pct   INT NOT NULL,                          -- percentage of the tuition refunded when a section is dropped
    next_reg_no  INT NOT NULL                           -- next registration number of the term
);

CREATE TABLE rooms (
    room_code  VARCHAR(6) PRIMARY KEY,
    building   VARCHAR(20) NOT NULL,
    seats      INT NOT NULL
);

CREATE TABLE time_slots (
    slot_code   VARCHAR(8) PRIMARY KEY,                 -- e.g. 'MWF-09'
    days        VARCHAR(3) NOT NULL,
    start_time  TIME NOT NULL,
    end_time    TIME NOT NULL
);

CREATE TABLE students (
    student_id    INT PRIMARY KEY,
    student_no    VARCHAR(8) NOT NULL UNIQUE,
    full_name     VARCHAR(40) NOT NULL,                 -- not unique
    program_code  VARCHAR(6) NOT NULL REFERENCES programs (program_code),
    status        VARCHAR(10) NOT NULL CHECK (status IN ('ACTIVE', 'WITHDRAWN')),
    standing      VARCHAR(10) NOT NULL CHECK (standing IN ('GOOD', 'PROBATION', 'HONORS')),
    gpa           NUMERIC(3, 2),                        -- NULL = no completed course yet
    balance       NUMERIC(10, 2) NOT NULL               -- amount owed (negative = credit)
);
CREATE INDEX students_status_idx ON students (status);

CREATE TABLE sections (
    section_id    INT PRIMARY KEY,
    term_code     VARCHAR(8) NOT NULL REFERENCES terms (term_code),
    course_code   VARCHAR(8) NOT NULL REFERENCES courses (course_code),
    section_no    VARCHAR(2) NOT NULL,                  -- '01', '02', ...
    slot_code     VARCHAR(8) NOT NULL REFERENCES time_slots (slot_code),
    room_code     VARCHAR(6) NOT NULL REFERENCES rooms (room_code),
    capacity      INT NOT NULL,                         -- enrolled students allowed
    waitlist_cap  INT NOT NULL,                         -- waiting students allowed
    status        VARCHAR(10) NOT NULL CHECK (status IN ('OPEN', 'CANCELLED')),
    UNIQUE (term_code, course_code, section_no)
);
CREATE INDEX sections_course_idx ON sections (course_code, term_code);
CREATE INDEX sections_room_idx ON sections (room_code, term_code);

CREATE TABLE enrollments (
    enrollment_id  SERIAL PRIMARY KEY,
    student_id     INT NOT NULL REFERENCES students (student_id),
    section_id     INT NOT NULL REFERENCES sections (section_id),
    reg_no         INT NOT NULL,                        -- registration number within the section's term
    status         VARCHAR(10) NOT NULL
                   CHECK (status IN ('ENROLLED', 'DROPPED', 'WITHDRAWN', 'COMPLETED', 'CANCELLED')),
    grade          VARCHAR(2) REFERENCES grade_scale (grade)   -- set for COMPLETED enrollments only
);
CREATE INDEX enrollments_student_idx ON enrollments (student_id);
CREATE INDEX enrollments_section_idx ON enrollments (section_id, status);

CREATE TABLE waitlist (
    section_id  INT NOT NULL REFERENCES sections (section_id),
    student_id  INT NOT NULL REFERENCES students (student_id),
    position    INT NOT NULL,                           -- 1 = next in line
    PRIMARY KEY (section_id, student_id)
);
CREATE INDEX waitlist_student_idx ON waitlist (student_id);

CREATE TABLE holds (
    student_id  INT NOT NULL REFERENCES students (student_id),
    hold_type   VARCHAR(10) NOT NULL CHECK (hold_type IN ('FINANCIAL', 'ADVISING', 'CONDUCT')),
    is_active   BOOLEAN NOT NULL,
    PRIMARY KEY (student_id, hold_type)
);

CREATE TABLE fee_ledger (
    entry_id    SERIAL PRIMARY KEY,
    student_id  INT NOT NULL REFERENCES students (student_id),
    term_code   VARCHAR(8) NOT NULL REFERENCES terms (term_code),
    section_id  INT REFERENCES sections (section_id),   -- NULL for payments, opening balances and late fees
    amount      NUMERIC(10, 2) NOT NULL,                -- positive = charge, negative = refund or payment
    kind        VARCHAR(10) NOT NULL CHECK (kind IN ('OPENING', 'TUITION', 'REFUND', 'PAYMENT', 'LATE_FEE'))
);
CREATE INDEX fee_ledger_student_idx ON fee_ledger (student_id);
CREATE INDEX fee_ledger_term_kind_idx ON fee_ledger (term_code, kind);

CREATE TABLE grade_changes (
    change_id      SERIAL PRIMARY KEY,
    enrollment_id  INT NOT NULL REFERENCES enrollments (enrollment_id),
    old_grade      VARCHAR(2) NOT NULL,
    new_grade      VARCHAR(2) NOT NULL
);
CREATE INDEX grade_changes_enrollment_idx ON grade_changes (enrollment_id);
