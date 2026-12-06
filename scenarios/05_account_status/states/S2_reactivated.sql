-- State S2 (reactivated users): charlie_brown and diana_prince are ACTIVE again (limits still zero).
UPDATE users SET status = 'ACTIVE' WHERE username IN ('charlie_brown', 'diana_prince');
