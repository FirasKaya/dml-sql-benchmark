-- Alternative state: bob has been unlocked by an administrator after five failures.
INSERT INTO audit_log (username, action) VALUES ('bob', 'UNLOCKED');
UPDATE users SET failed_logins = 0 WHERE username = 'bob';
