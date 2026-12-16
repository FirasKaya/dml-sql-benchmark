-- Alternative state: registration for Fall 2026 is closed (no term is open).
UPDATE terms SET is_open = FALSE WHERE term_code = '2026-FA';
