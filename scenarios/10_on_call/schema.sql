-- Scenario 10: Hospital On-Call Scheduling
-- Schema Definition (this file is shown to the model; source and design: build_family.py)

DROP TABLE IF EXISTS duty_log CASCADE;
DROP TABLE IF EXISTS assignments CASCADE;
DROP TABLE IF EXISTS shifts CASCADE;
DROP TABLE IF EXISTS doctors CASCADE;

CREATE TABLE doctors (
    doctor_id  INT PRIMARY KEY,
    full_name  VARCHAR(60) UNIQUE NOT NULL,
    specialty  VARCHAR(30) NOT NULL            -- the ward the doctor may cover
);

CREATE TABLE shifts (
    shift_id     INT PRIMARY KEY,
    shift_code   VARCHAR(20) UNIQUE NOT NULL,
    ward         VARCHAR(30) NOT NULL,
    min_on_call  INT NOT NULL CHECK (min_on_call >= 0),     -- doctors that must stay on call
    max_on_call  INT NOT NULL CHECK (max_on_call >= min_on_call)
);

CREATE TABLE assignments (
    shift_id   INT NOT NULL REFERENCES shifts (shift_id),
    doctor_id  INT NOT NULL REFERENCES doctors (doctor_id),
    on_call    BOOLEAN NOT NULL,
    PRIMARY KEY (shift_id, doctor_id)
);

CREATE TABLE duty_log (
    log_id     SERIAL PRIMARY KEY,
    shift_id   INT NOT NULL REFERENCES shifts (shift_id),
    doctor_id  INT NOT NULL REFERENCES doctors (doctor_id),
    action     VARCHAR(10) NOT NULL CHECK (action IN ('ON_CALL', 'OFF_CALL'))
);
