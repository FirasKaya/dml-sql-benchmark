-- Scenario 26: Project Portfolio Operations (large data set)
-- Invariant (Application Domain Rule) Validation Functions. The cross-row rules of domain_rules.md live in the
-- application, not in table constraints.

CREATE OR REPLACE FUNCTION check_portfolio_xl_rules()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    -- money
    IF EXISTS (
        SELECT 1 FROM projects p
        LEFT JOIN (SELECT project_code, sum(subtotal) AS s FROM invoices WHERE status <> 'VOID' GROUP BY project_code) i
               ON i.project_code = p.project_code
        WHERE p.spent <> COALESCE(i.s, 0)
    ) THEN
        v_violations := array_append(v_violations, 'PX_SPENT: a project''s spent differs from the subtotals of its invoices that are not void.');
    END IF;
    IF EXISTS (SELECT 1 FROM projects WHERE spent > budget) THEN
        v_violations := array_append(v_violations, 'PX_BUDGET: a project has invoiced more than its budget.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM clients c
        LEFT JOIN (SELECT p.client_id, sum(i.total - i.amount_paid) AS s
                   FROM invoices i JOIN projects p ON p.project_code = i.project_code
                   WHERE i.status = 'ISSUED' GROUP BY p.client_id) b ON b.client_id = c.client_id
        WHERE c.balance <> COALESCE(b.s, 0)
    ) THEN
        v_violations := array_append(v_violations, 'PX_CLIENT_BALANCE: a client''s balance differs from the open amounts of its issued invoices.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM invoices i
        LEFT JOIN (SELECT invoice_id, sum(amount) AS s FROM invoice_lines GROUP BY invoice_id) l ON l.invoice_id = i.invoice_id
        WHERE i.subtotal <> COALESCE(l.s, 0) OR i.total <> i.subtotal - i.discount OR i.discount < 0
           OR i.amount_paid < 0 OR i.amount_paid > i.total
           OR (i.status = 'PAID') <> (i.amount_paid = i.total AND i.status <> 'VOID' AND i.status <> 'DRAFT')
           OR (i.status IN ('DRAFT', 'VOID') AND i.amount_paid <> 0)
    ) OR EXISTS (
        SELECT 1 FROM invoice_lines WHERE amount <> round(hours * rate, 2)
    ) THEN
        v_violations := array_append(v_violations, 'PX_INVOICE_AMOUNTS: an invoice''s amounts, payment state or lines do not match.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM invoices i
        LEFT JOIN (SELECT invoice_id, sum(amount) AS s FROM payments GROUP BY invoice_id) p ON p.invoice_id = i.invoice_id
        WHERE i.amount_paid <> COALESCE(p.s, 0)
    ) THEN
        v_violations := array_append(v_violations, 'PX_PAYMENTS: an invoice''s amount_paid differs from its payments.');
    END IF;
    -- billing of timesheets
    IF EXISTS (SELECT 1 FROM timesheets WHERE (status = 'BILLED') <> (invoice_id IS NOT NULL))
       OR EXISTS (
        SELECT 1 FROM timesheets s JOIN tasks t ON t.task_id = s.task_id JOIN invoices i ON i.invoice_id = s.invoice_id
        WHERE i.status = 'VOID' OR i.project_code <> t.project_code OR i.period <> s.period
    ) OR EXISTS (
        SELECT 1
        FROM (SELECT l.invoice_id, l.employee_id, l.hours FROM invoice_lines l
              JOIN invoices i ON i.invoice_id = l.invoice_id WHERE i.status <> 'VOID') l
        FULL JOIN (SELECT invoice_id, employee_id, sum(hours) AS hours FROM timesheets
                   WHERE invoice_id IS NOT NULL GROUP BY invoice_id, employee_id) b
               ON b.invoice_id = l.invoice_id AND b.employee_id = l.employee_id
        WHERE l.hours IS DISTINCT FROM b.hours
    ) THEN
        v_violations := array_append(v_violations, 'PX_BILLED_HOURS: invoice lines and billed timesheets do not match.');
    END IF;
    -- capacity
    IF EXISTS (
        SELECT 1 FROM timesheets WHERE status <> 'REJECTED' GROUP BY employee_id, period HAVING sum(hours) > 160
    ) THEN
        v_violations := array_append(v_violations, 'PX_HOURS_CAP: an employee logged more than 160 hours in a month.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM tasks WHERE status IN ('TODO', 'IN_PROGRESS') AND assignee_id IS NOT NULL
        GROUP BY assignee_id HAVING count(*) > 6
    ) THEN
        v_violations := array_append(v_violations, 'PX_TASK_CAP: an employee has more than 6 open tasks.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM projects WHERE status IN ('PLANNED', 'ACTIVE', 'AT_RISK', 'ON_HOLD')
        GROUP BY manager_id HAVING count(*) > 5
    ) THEN
        v_violations := array_append(v_violations, 'PX_MANAGER_CAP: a manager leads more than 5 open projects.');
    END IF;
    -- membership and work state
    IF EXISTS (
        SELECT 1 FROM projects p WHERE p.status IN ('ACTIVE', 'AT_RISK', 'ON_HOLD')
          AND NOT EXISTS (SELECT 1 FROM project_members m WHERE m.project_code = p.project_code)
    ) OR EXISTS (
        SELECT 1 FROM projects p JOIN project_members m ON m.project_code = p.project_code WHERE p.status = 'ARCHIVED'
    ) THEN
        v_violations := array_append(v_violations, 'PX_MEMBERS: a running or on-hold project has no member, or an archived project still has members.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM tasks t
        WHERE t.status IN ('TODO', 'IN_PROGRESS') AND t.assignee_id IS NOT NULL
          AND NOT EXISTS (SELECT 1 FROM project_members m
                          WHERE m.project_code = t.project_code AND m.employee_id = t.assignee_id)
    ) THEN
        v_violations := array_append(v_violations, 'PX_ASSIGNEE: an open task is assigned to an employee who is not a member of its project.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM projects p JOIN tasks t ON t.project_code = p.project_code
        WHERE p.status IN ('CLOSED', 'ARCHIVED') AND t.status IN ('TODO', 'IN_PROGRESS')
    ) OR EXISTS (
        SELECT 1 FROM projects p JOIN tasks t ON t.project_code = p.project_code JOIN timesheets s ON s.task_id = t.task_id
        WHERE p.status IN ('CLOSED', 'ARCHIVED') AND s.status IN ('SUBMITTED', 'APPROVED')
    ) THEN
        v_violations := array_append(v_violations, 'PX_CLOSED_WORK: a closed or archived project has an open task or unbilled hours.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM projects p JOIN tasks t ON t.project_code = p.project_code JOIN timesheets s ON s.task_id = t.task_id
        WHERE p.status = 'PLANNED'
    ) OR EXISTS (
        SELECT 1 FROM projects p JOIN invoices i ON i.project_code = p.project_code WHERE p.status = 'PLANNED'
    ) THEN
        v_violations := array_append(v_violations, 'PX_PLANNED_WORK: a planned project has timesheets or invoices.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM projects p JOIN invoices i ON i.project_code = p.project_code
        WHERE p.status = 'ARCHIVED' AND i.status IN ('DRAFT', 'ISSUED')
    ) OR EXISTS (
        SELECT 1 FROM clients c JOIN projects p ON p.client_id = c.client_id
        WHERE c.status = 'ARCHIVED' AND p.status <> 'ARCHIVED'
    ) THEN
        v_violations := array_append(v_violations, 'PX_ARCHIVE: an archived project has an open invoice, or an archived client has a project that is not archived.');
    END IF;
    -- logs
    IF EXISTS (
        SELECT 1 FROM projects p
        LEFT JOIN (SELECT DISTINCT ON (project_code) project_code, new_status FROM project_status_history
                   ORDER BY project_code, hist_id DESC) h ON h.project_code = p.project_code
        WHERE h.new_status IS DISTINCT FROM p.status
    ) THEN
        v_violations := array_append(v_violations, 'PX_STATUS_HISTORY: a project''s status differs from its last status history row.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM invoices i
        LEFT JOIN (SELECT DISTINCT ON (entity_id) entity_id, action FROM audit_log WHERE entity = 'INVOICE'
                   ORDER BY entity_id, audit_id DESC) a ON a.entity_id = i.invoice_id::text
        WHERE a.action IS DISTINCT FROM i.status
    ) OR EXISTS (
        SELECT 1 FROM clients c
        WHERE (c.status = 'ARCHIVED') <> EXISTS (SELECT 1 FROM audit_log a
                                                 WHERE a.entity = 'CLIENT' AND a.entity_id = c.client_id::text
                                                   AND a.action = 'ARCHIVED')
    ) THEN
        v_violations := array_append(v_violations, 'PX_AUDIT: an invoice''s status differs from its last audit row, or a client archive is not audited.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM employees e
        JOIN (SELECT DISTINCT ON (employee_id) employee_id, new_rate FROM rate_changes
              ORDER BY employee_id, change_id DESC) r ON r.employee_id = e.employee_id
        WHERE r.new_rate <> e.hourly_rate
    ) THEN
        v_violations := array_append(v_violations, 'PX_RATE_LEDGER: an employee''s rate differs from the last rate change.');
    END IF;
    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;
