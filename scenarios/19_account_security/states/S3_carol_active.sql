-- Alternative state: carol has been unlocked already.
UPDATE users SET status = 'ACTIVE', failed_logins = 0 WHERE username = 'carol';
INSERT INTO audit_log (username, action) VALUES ('carol', 'UNLOCKED');
