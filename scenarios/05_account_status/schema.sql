-- Scenario 05: Account Security Governance & Access Control
-- Schema Definition

DROP TABLE IF EXISTS security_audit_logs CASCADE;
DROP TABLE IF EXISTS account_limits CASCADE;
DROP TABLE IF EXISTS user_sessions CASCADE;
DROP TABLE IF EXISTS users CASCADE;

CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    role VARCHAR(30) NOT NULL CHECK (role IN ('CUSTOMER', 'AGENT', 'MANAGER', 'ADMIN')),
    status VARCHAR(30) NOT NULL CHECK (status IN ('ACTIVE', 'SUSPENDED', 'FROZEN', 'CLOSED')),
    kyc_tier INT NOT NULL DEFAULT 1 CHECK (kyc_tier BETWEEN 0 AND 3),
    failed_login_count INT NOT NULL DEFAULT 0 CHECK (failed_login_count >= 0),
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE user_sessions (
    id SERIAL PRIMARY KEY,
    user_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_token VARCHAR(64) UNIQUE NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    ip_address VARCHAR(45) NOT NULL,
    expires_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE account_limits (
    user_id INT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    daily_transfer_limit NUMERIC(12, 2) NOT NULL CHECK (daily_transfer_limit >= 0),
    single_transaction_limit NUMERIC(12, 2) NOT NULL CHECK (single_transaction_limit >= 0),
    is_overdraft_allowed BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE security_audit_logs (
    id SERIAL PRIMARY KEY,
    user_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    event_type VARCHAR(50) NOT NULL,
    performed_by VARCHAR(50) NOT NULL,
    details TEXT,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_status ON users(status);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_sessions_user_active ON user_sessions(user_id, is_active);
CREATE INDEX idx_audit_user ON security_audit_logs(user_id);
