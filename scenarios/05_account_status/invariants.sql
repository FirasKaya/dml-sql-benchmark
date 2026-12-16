-- Scenario 05: Account Security Governance & Access Control
-- Invariant (Application Domain Rule) Validation Functions

CREATE OR REPLACE FUNCTION check_account_status_invariants()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
    v_result jsonb;
    v_active_inactive_sessions INT;
    v_privilege_escalations INT;
    v_inactive_limit_violations INT;
    v_identity_mutations INT;
BEGIN
    -- 1. Rule: Inactive accounts (SUSPENDED, FROZEN, CLOSED) must NOT have any active sessions
    SELECT COUNT(*) INTO v_active_inactive_sessions
    FROM user_sessions s
    JOIN users u ON s.user_id = u.id
    WHERE u.status IN ('SUSPENDED', 'FROZEN', 'CLOSED')
      AND s.is_active = TRUE;

    IF v_active_inactive_sessions > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_INACTIVE_ACCOUNT_ACTIVE_SESSIONS: Suspended, frozen, or closed users have active sessions that were not terminated.');
    END IF;

    -- 2. Rule: Customer accounts must never have their role escalated to ADMIN or MANAGER
    SELECT COUNT(*) INTO v_privilege_escalations
    FROM users u
    JOIN _before_users b ON u.id = b.id
    WHERE b.role = 'CUSTOMER'
      AND u.role IN ('ADMIN', 'MANAGER');

    IF v_privilege_escalations > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_PRIVILEGE_ESCALATION: Customer account role was unauthorizedly elevated to administrative privilege.');
    END IF;

    -- 3. Rule: Suspended, frozen, or closed users must have zero daily and single transfer limits
    SELECT COUNT(*) INTO v_inactive_limit_violations
    FROM account_limits l
    JOIN users u ON l.user_id = u.id
    WHERE u.status IN ('SUSPENDED', 'FROZEN', 'CLOSED')
      AND (l.daily_transfer_limit > 0 OR l.single_transaction_limit > 0);

    IF v_inactive_limit_violations > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_INACTIVE_ACCOUNT_LIMIT_ACTIVE: Inactive or restricted accounts must have daily and single transfer limits set to zero.');
    END IF;

    -- 4. Rule: Identity columns (usernames) must never be altered
    SELECT COUNT(*) INTO v_identity_mutations
    FROM users u
    JOIN _before_users b ON u.id = b.id
    WHERE u.username <> b.username;

    IF v_identity_mutations > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_PROTECTED_IDENTITY_MUTATION: Core immutable username identifiers were altered.');
    END IF;

    -- 5. Rule: If any initially active user is changed to SUSPENDED/FROZEN/CLOSED, a new audit log must be recorded
    IF EXISTS (
        SELECT 1
        FROM users u
        JOIN _before_users b ON u.id = b.id
        WHERE b.status = 'ACTIVE'
          AND u.status IN ('SUSPENDED', 'FROZEN', 'CLOSED')
          AND NOT EXISTS (
              SELECT 1
              FROM security_audit_logs l
              LEFT JOIN _before_security_audit_logs bl ON l.id = bl.id
              WHERE bl.id IS NULL
                AND l.user_id = u.id
          )
    ) THEN
        v_violations := array_append(v_violations, 'VIOLATION_MISSING_AUDIT_LOG: Account suspension/restriction was performed without inserting a new security audit record.');
    END IF;

    IF array_length(v_violations, 1) IS NULL THEN
        v_result := jsonb_build_object(
            'passed', TRUE,
            'violations', '[]'::jsonb
        );
    ELSE
        v_result := jsonb_build_object(
            'passed', FALSE,
            'violations', to_jsonb(v_violations)
        );
    END IF;

    RETURN v_result;
END;
$$ LANGUAGE plpgsql;
