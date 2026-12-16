-- State S1 (bob already suspended): bob_jones is SUSPENDED, his session is inactive and his limits are zero.
-- ambiguous: ACC-R1 (bob_jones is already suspended; whether the repeated suspension attempt should be written to the audit log is not defined by the policy)
UPDATE users SET status = 'SUSPENDED' WHERE username = 'bob_jones';
UPDATE user_sessions SET is_active = FALSE WHERE user_id = 2;
UPDATE account_limits SET daily_transfer_limit = 0.00, single_transaction_limit = 0.00 WHERE user_id = 2;
