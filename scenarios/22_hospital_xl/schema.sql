-- Scenario 22: Hospital Rostering and On-Call Scheduling (large data set)
-- Schema Definition (this file is shown to the model; source and design: build_family.py)

DROP TABLE IF EXISTS overtime_entries CASCADE;
DROP TABLE IF EXISTS overtime_accounts CASCADE;
DROP TABLE IF EXISTS swap_requests CASCADE;
DROP TABLE IF EXISTS leave_events CASCADE;
DROP TABLE IF EXISTS leave_requests CASCADE;
DROP TABLE IF EXISTS assignment_history CASCADE;
DROP TABLE IF EXISTS assignments CASCADE;
DROP TABLE IF EXISTS shifts CASCADE;
DROP TABLE IF EXISTS roster_weeks CASCADE;
DROP TABLE IF EXISTS doctor_qualifications CASCADE;
DROP TABLE IF EXISTS doctors CASCADE;
DROP TABLE IF EXISTS qualifications CASCADE;
DROP TABLE IF EXISTS departments CASCADE;

CREATE TABLE departments (
    dept_code  VARCHAR(5) PRIMARY KEY,
    name       VARCHAR(40) NOT NULL UNIQUE
);

CREATE TABLE qualifications (
    qual_code  VARCHAR(6) PRIMARY KEY,
    name       VARCHAR(60) NOT NULL
);

CREATE TABLE doctors (
    doctor_id        INT PRIMARY KEY,
    staff_no         VARCHAR(8) NOT NULL UNIQUE,
    full_name        VARCHAR(60) NOT NULL,            -- without title; not unique
    dept_code        VARCHAR(5) NOT NULL REFERENCES departments (dept_code),
    grade            VARCHAR(10) NOT NULL CHECK (grade IN ('RESIDENT', 'SPECIALIST', 'CONSULTANT')),
    hourly_rate      NUMERIC(8, 2) NOT NULL,
    contract_hours   INT NOT NULL,                    -- contracted working hours per roster week
    weekly_limit     INT NOT NULL,                    -- maximum number of shifts per roster week
    leave_days_left  INT NOT NULL,                    -- remaining annual leave days
    status           VARCHAR(10) NOT NULL CHECK (status IN ('ACTIVE', 'SUSPENDED'))
);
CREATE INDEX doctors_dept_idx ON doctors (dept_code);

CREATE TABLE doctor_qualifications (
    doctor_id    INT NOT NULL REFERENCES doctors (doctor_id),
    qual_code    VARCHAR(6) NOT NULL REFERENCES qualifications (qual_code),
    valid_until  DATE NOT NULL,                       -- the certificate is valid up to and including this day
    PRIMARY KEY (doctor_id, qual_code)
);

CREATE TABLE roster_weeks (
    week_no    INT PRIMARY KEY,
    monday     DATE NOT NULL UNIQUE,                  -- first day of the week (Monday to Sunday)
    is_closed  BOOLEAN NOT NULL,                      -- closed weeks are history: their assignments never change
    ot_paid    BOOLEAN NOT NULL                       -- the overtime pay run of this week has been done
);

CREATE TABLE shifts (
    shift_id       INT PRIMARY KEY,
    dept_code      VARCHAR(5) NOT NULL REFERENCES departments (dept_code),
    shift_date     DATE NOT NULL,
    kind           VARCHAR(5) NOT NULL CHECK (kind IN ('EARLY', 'LATE', 'NIGHT')),
    week_no        INT NOT NULL REFERENCES roster_weeks (week_no),
    starts_at      TIMESTAMP NOT NULL,
    ends_at        TIMESTAMP NOT NULL,
    hours          NUMERIC(3, 1) NOT NULL,
    min_staff      INT NOT NULL,                      -- doctors that must be assigned
    max_staff      INT NOT NULL,                      -- doctors that may be assigned
    needs_senior   BOOLEAN NOT NULL,                  -- at least one SPECIALIST or CONSULTANT must be assigned
    required_qual  VARCHAR(6) REFERENCES qualifications (qual_code),   -- NULL = no qualification needed
    UNIQUE (dept_code, shift_date, kind)
);
CREATE INDEX shifts_week_idx ON shifts (week_no);

CREATE TABLE assignments (
    assignment_id  SERIAL PRIMARY KEY,
    shift_id       INT NOT NULL REFERENCES shifts (shift_id),
    doctor_id      INT NOT NULL REFERENCES doctors (doctor_id)
);
CREATE INDEX assignments_shift_idx ON assignments (shift_id);
CREATE INDEX assignments_doctor_idx ON assignments (doctor_id);

CREATE TABLE assignment_history (
    hist_id    SERIAL PRIMARY KEY,
    shift_id   INT NOT NULL REFERENCES shifts (shift_id),
    doctor_id  INT NOT NULL REFERENCES doctors (doctor_id),
    action     VARCHAR(3) NOT NULL CHECK (action IN ('ON', 'OFF')),     -- the doctor joins / leaves the shift
    reason     VARCHAR(8) NOT NULL CHECK (reason IN ('ROSTER', 'DROP', 'COVER', 'SWAP', 'LEAVE', 'SUSPEND'))
);
CREATE INDEX assignment_history_shift_doctor_idx ON assignment_history (shift_id, doctor_id);

CREATE TABLE leave_requests (
    leave_id   INT PRIMARY KEY,
    doctor_id  INT NOT NULL REFERENCES doctors (doctor_id),
    kind       VARCHAR(6) NOT NULL CHECK (kind IN ('ANNUAL', 'STUDY')),
    first_day  DATE NOT NULL,
    last_day   DATE NOT NULL,
    days       INT NOT NULL,                          -- last_day - first_day + 1
    status     VARCHAR(10) NOT NULL CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED'))
);
CREATE INDEX leave_requests_doctor_idx ON leave_requests (doctor_id);

CREATE TABLE leave_events (
    event_id   SERIAL PRIMARY KEY,
    doctor_id  INT NOT NULL REFERENCES doctors (doctor_id),
    delta      INT NOT NULL,                          -- leave days added (positive) or taken (negative)
    reason     VARCHAR(10) NOT NULL CHECK (reason IN ('ALLOWANCE', 'LEAVE', 'BONUS')),
    leave_id   INT REFERENCES leave_requests (leave_id)
);
CREATE INDEX leave_events_doctor_idx ON leave_events (doctor_id);

CREATE TABLE swap_requests (
    swap_id             SERIAL PRIMARY KEY,
    requester_id        INT NOT NULL REFERENCES doctors (doctor_id),
    requester_shift_id  INT NOT NULL REFERENCES shifts (shift_id),    -- the shift the requester gives away
    partner_id          INT NOT NULL REFERENCES doctors (doctor_id),
    partner_shift_id    INT NOT NULL REFERENCES shifts (shift_id),    -- the shift the requester takes over
    status              VARCHAR(10) NOT NULL CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED'))
);
CREATE INDEX swap_requests_requester_idx ON swap_requests (requester_id);
CREATE INDEX swap_requests_partner_idx ON swap_requests (partner_id);

CREATE TABLE overtime_accounts (
    doctor_id   INT PRIMARY KEY REFERENCES doctors (doctor_id),
    hours_due   NUMERIC(6, 1) NOT NULL,               -- overtime hours booked and not yet paid out
    amount_due  NUMERIC(10, 2) NOT NULL               -- overtime pay booked and not yet paid out
);

CREATE TABLE overtime_entries (
    entry_id   SERIAL PRIMARY KEY,
    doctor_id  INT NOT NULL REFERENCES doctors (doctor_id),
    week_no    INT REFERENCES roster_weeks (week_no), -- NULL for a payout
    hours      NUMERIC(6, 1) NOT NULL,
    amount     NUMERIC(10, 2) NOT NULL,
    kind       VARCHAR(8) NOT NULL CHECK (kind IN ('PAY_RUN', 'EXTRA', 'PAYOUT'))
);
CREATE INDEX overtime_entries_doctor_idx ON overtime_entries (doctor_id);
