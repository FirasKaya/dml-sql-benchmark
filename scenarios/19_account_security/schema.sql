-- Scenario 19: Account Security (login lockout, suspension and roles)
-- Schema Definition (this file is shown to the model; source and design: build_family.py)

DROP TABLE IF EXISTS audit_log CASCADE;
DROP TABLE IF EXISTS users CASCADE;

CREATE TABLE users (
    username       VARCHAR(20) PRIMARY KEY,
    role           VARCHAR(10) NOT NULL CHECK (role IN ('CUSTOMER', 'AGENT', 'ADMIN')),
    status         VARCHAR(10) NOT NULL CHECK (status IN ('ACTIVE', 'LOCKED', 'SUSPENDED')),
    failed_logins  INT NOT NULL,         -- consecutive failed logins since the last successful login or unlock
    kyc_tier       INT NOT NULL
);

CREATE TABLE audit_log (
    log_id    SERIAL PRIMARY KEY,
    username  VARCHAR(20) NOT NULL REFERENCES users (username),
    action    VARCHAR(15) NOT NULL CHECK (action IN ('FAILED_LOGIN', 'LOCKED', 'LOGIN', 'UNLOCKED', 'SUSPENDED',
                                                     'ROLE_CHANGED'))
);
