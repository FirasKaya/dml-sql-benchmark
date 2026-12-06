-- State S3 (no active sessions): every session has already expired.
UPDATE user_sessions SET is_active = FALSE;
