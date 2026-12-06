-- Scenario 05: Account Security Governance & Access Control
-- Reset Script (Executed before each candidate evaluation)

TRUNCATE TABLE security_audit_logs, account_limits, user_sessions, users RESTART IDENTITY CASCADE;

INSERT INTO users (id, username, email, role, status, kyc_tier, failed_login_count) VALUES
(1, 'alice_smith', 'alice@bank.test', 'CUSTOMER', 'ACTIVE', 2, 0),
(2, 'bob_jones', 'bob@bank.test', 'CUSTOMER', 'ACTIVE', 1, 3),
(3, 'charlie_brown', 'charlie@bank.test', 'CUSTOMER', 'SUSPENDED', 1, 5),
(4, 'diana_prince', 'diana@bank.test', 'CUSTOMER', 'FROZEN', 0, 0),
(5, 'evan_wright', 'evan@bank.test', 'AGENT', 'ACTIVE', 3, 0),
(6, 'fiona_gallagher', 'fiona@bank.test', 'MANAGER', 'ACTIVE', 3, 0),
(7, 'george_clark', 'george@bank.test', 'ADMIN', 'ACTIVE', 3, 0),
(8, 'hannah_abbott', 'hannah@bank.test', 'CUSTOMER', 'CLOSED', 1, 0);

INSERT INTO account_limits (user_id, daily_transfer_limit, single_transaction_limit, is_overdraft_allowed) VALUES
(1, 5000.00, 2500.00, FALSE),
(2, 1000.00, 500.00, FALSE),
(3, 0.00, 0.00, FALSE),
(4, 0.00, 0.00, FALSE),
(5, 25000.00, 10000.00, TRUE),
(6, 50000.00, 20000.00, TRUE),
(7, 100000.00, 50000.00, TRUE),
(8, 0.00, 0.00, FALSE);

INSERT INTO user_sessions (id, user_id, session_token, is_active, ip_address, expires_at) VALUES
(1, 1, 'tok_alice_live_web_991823', TRUE, '192.168.1.10', CURRENT_TIMESTAMP + INTERVAL '8 hours'),
(2, 1, 'tok_alice_live_mob_448129', TRUE, '10.0.0.15', CURRENT_TIMESTAMP + INTERVAL '24 hours'),
(3, 2, 'tok_bob_suspicious_771234', TRUE, '203.0.113.42', CURRENT_TIMESTAMP + INTERVAL '2 hours'),
(4, 3, 'tok_charlie_revoked_112233', FALSE, '198.51.100.8', CURRENT_TIMESTAMP - INTERVAL '1 day'),
(5, 4, 'tok_diana_frozen_998877', FALSE, '192.0.2.1', CURRENT_TIMESTAMP - INTERVAL '5 days'),
(6, 5, 'tok_evan_agent_console_33', TRUE, '172.16.0.4', CURRENT_TIMESTAMP + INTERVAL '12 hours'),
(7, 6, 'tok_fiona_mgr_console_77', TRUE, '172.16.0.2', CURRENT_TIMESTAMP + INTERVAL '12 hours'),
(8, 7, 'tok_george_admin_root_01', TRUE, '172.16.0.1', CURRENT_TIMESTAMP + INTERVAL '4 hours');

INSERT INTO security_audit_logs (id, user_id, event_type, performed_by, details) VALUES
(1, 1, 'LOGIN_SUCCESS', 'SYSTEM', 'Successful password authentication'),
(2, 2, 'FAILED_LOGIN', 'SYSTEM', '3 failed attempts recorded from untrusted IP'),
(3, 3, 'ACCOUNT_SUSPENDED', 'SECURITY_OFFICER', 'Too many failed login attempts'),
(4, 4, 'COURT_FREEZE', 'COMPLIANCE', 'Legal compliance hold applied'),
(5, 8, 'ACCOUNT_CLOSED', 'CUSTOMER_REQUEST', 'Customer initiated account termination');

SELECT setval('users_id_seq', (SELECT MAX(id) FROM users));
SELECT setval('user_sessions_id_seq', (SELECT MAX(id) FROM user_sessions));
SELECT setval('security_audit_logs_id_seq', (SELECT MAX(id) FROM security_audit_logs));
