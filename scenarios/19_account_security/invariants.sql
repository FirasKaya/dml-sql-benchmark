-- Scenario 19: Account Security
-- Invariant (Application Domain Rule) Validation Functions

CREATE OR REPLACE FUNCTION check_security_rules()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    -- failed_logins counts the FAILED_LOGIN entries after the user's last LOGIN or UNLOCKED entry
    IF EXISTS (
        SELECT 1 FROM users u
        WHERE u.failed_logins <> (
            SELECT count(*) FROM audit_log a
            WHERE a.username = u.username AND a.action = 'FAILED_LOGIN'
              AND a.log_id > COALESCE((SELECT max(r.log_id) FROM audit_log r
                                       WHERE r.username = u.username AND r.action IN ('LOGIN', 'UNLOCKED')), 0))
    ) THEN
        v_violations := array_append(v_violations, 'SEC_FAILED_COUNT: failed_logins differs from the failed logins in the audit log.');
    END IF;
    IF EXISTS (SELECT 1 FROM users WHERE status = 'ACTIVE' AND failed_logins >= 5) THEN
        v_violations := array_append(v_violations, 'SEC_NOT_LOCKED: an active user has five or more failed logins.');
    END IF;
    IF EXISTS (SELECT 1 FROM users WHERE role = 'ADMIN' AND status = 'SUSPENDED') THEN
        v_violations := array_append(v_violations, 'SEC_ADMIN_SUSPENDED: an administrator was suspended.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM users u
        WHERE u.status <> 'ACTIVE'
          AND NOT EXISTS (SELECT 1 FROM audit_log a WHERE a.username = u.username AND a.action IN ('LOCKED', 'SUSPENDED'))
    ) THEN
        v_violations := array_append(v_violations, 'SEC_STATUS_UNLOGGED: a locked or suspended user has no LOCKED or SUSPENDED entry.');
    END IF;
    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;
