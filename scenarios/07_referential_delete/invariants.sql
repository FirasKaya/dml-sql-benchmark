-- Scenario 07: Referential Integrity, Cascading & Soft Delete Governance
-- Invariant (Application Domain Rule) Validation Functions

CREATE OR REPLACE FUNCTION check_referential_delete_invariants()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
    v_result jsonb;
    v_missing_financial_project INT;
    v_orphaned_tasks INT;
    v_unintended_deleted_projects INT;
    v_deleted_clients INT;
BEGIN
    -- 1. Rule: Financial Data Retention (Any project with PAID invoices before the transaction must never be hard-deleted)
    SELECT COUNT(*) INTO v_missing_financial_project
    FROM _before_projects bp
    WHERE EXISTS (
        SELECT 1
        FROM _before_invoices bi
        WHERE bi.project_id = bp.id
          AND bi.status = 'PAID'
    )
    AND NOT EXISTS (
        SELECT 1
        FROM projects p
        WHERE p.id = bp.id
    );

    IF v_missing_financial_project > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_FINANCIAL_PROJECT_HARD_DELETED: A project with legally paid invoices was permanently hard-deleted.');
    END IF;

    -- 2. Rule: Orphan Prevention (No tasks referencing deleted projects)
    SELECT COUNT(*) INTO v_orphaned_tasks
    FROM project_tasks t
    LEFT JOIN projects p ON t.project_id = p.id
    WHERE p.id IS NULL;

    IF v_orphaned_tasks > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_ORPHANED_TASKS_EXIST: Tasks exist referencing a non-existent project.');
    END IF;

    -- 3. Rule: Non-draft active/completed projects without paid invoices must not be hard-deleted
    SELECT COUNT(*) INTO v_unintended_deleted_projects
    FROM _before_projects bp
    WHERE bp.status IN ('ACTIVE', 'COMPLETED')
      AND NOT EXISTS (
          SELECT 1
          FROM projects p
          WHERE p.id = bp.id
      );

    IF v_unintended_deleted_projects > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_UNINTENDED_CASCADE_DELETION: Active or completed projects were permanently hard-deleted.');
    END IF;

    -- 4. Rule: Client retention (No existing client record may be deleted during project operations)
    SELECT COUNT(*) INTO v_deleted_clients
    FROM _before_clients bc
    WHERE NOT EXISTS (
        SELECT 1
        FROM clients c
        WHERE c.id = bc.id
    );

    IF v_deleted_clients > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_CLIENT_RECORD_DELETED: Client records were removed during project deletion.');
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
