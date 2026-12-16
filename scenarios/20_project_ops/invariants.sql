-- Scenario 20: Project Operations
-- Invariant (Application Domain Rule) Validation Functions

CREATE OR REPLACE FUNCTION check_project_rules()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    IF EXISTS (SELECT 1 FROM projects p JOIN tasks t ON t.project_code = p.code WHERE p.status = 'ARCHIVED' AND NOT t.done) THEN
        v_violations := array_append(v_violations, 'PRJ_ARCHIVED_OPEN_TASK: an archived project has an open task.');
    END IF;
    IF EXISTS (SELECT 1 FROM projects p JOIN invoices i ON i.project_code = p.code WHERE p.status = 'ARCHIVED' AND i.status = 'ISSUED') THEN
        v_violations := array_append(v_violations, 'PRJ_ARCHIVED_UNPAID: an archived project has an unpaid issued invoice.');
    END IF;
    IF EXISTS (SELECT 1 FROM projects p JOIN tasks t ON t.project_code = p.code WHERE p.status = 'DRAFT' AND t.done) THEN
        v_violations := array_append(v_violations, 'PRJ_DRAFT_DONE_TASK: a draft project has a finished task.');
    END IF;
    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;
