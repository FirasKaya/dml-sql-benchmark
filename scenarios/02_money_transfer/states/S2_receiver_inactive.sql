-- State S2 (roles swapped): ACC-002 is inactive and ACC-003 is active.
UPDATE accounts SET is_active = FALSE WHERE account_number = 'ACC-002';
UPDATE accounts SET is_active = TRUE WHERE account_number = 'ACC-003';
