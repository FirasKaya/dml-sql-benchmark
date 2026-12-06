-- Alternative state: alice has no failed logins (she logged in successfully).
UPDATE users SET failed_logins = 0 WHERE username = 'alice';
INSERT INTO audit_log (username, action) VALUES ('alice', 'LOGIN');
