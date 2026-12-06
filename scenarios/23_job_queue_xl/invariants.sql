-- Scenario 23: Multi-Tenant Job Queue (large data set)
-- Invariant (Application Domain Rule) Validation Functions. As in queue libraries built on SELECT ... FOR UPDATE
-- SKIP LOCKED, the rules live in the application, not in table constraints (no UNIQUE on queue positions).

CREATE OR REPLACE FUNCTION check_job_queue_xl_rules()
RETURNS jsonb AS $$
DECLARE
    v text[] := ARRAY[]::text[];
BEGIN
    IF EXISTS (
        SELECT 1 FROM (SELECT worker_id, count(*) AS n FROM jobs WHERE status = 'RUNNING' GROUP BY worker_id) r
        JOIN workers w ON w.worker_id = r.worker_id WHERE r.n > w.max_running
    ) THEN
        v := array_append(v, 'JQX_WORKER_CAPACITY: a worker holds more RUNNING jobs than its max_running.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM (SELECT tenant_id, count(*) AS n FROM jobs WHERE status = 'RUNNING' GROUP BY tenant_id) r
        JOIN tenants t ON t.tenant_id = r.tenant_id WHERE r.n > t.max_running
    ) THEN
        v := array_append(v, 'JQX_TENANT_QUOTA: a tenant has more RUNNING jobs than its max_running.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM jobs
        WHERE (status IN ('QUEUED', 'CANCELLED') AND worker_id IS NOT NULL)
           OR (status IN ('RUNNING', 'SUCCEEDED', 'FAILED', 'DEAD') AND worker_id IS NULL)
    ) OR EXISTS (
        SELECT 1 FROM jobs j JOIN workers w ON w.worker_id = j.worker_id WHERE j.status = 'RUNNING' AND w.status = 'OFFLINE'
    ) THEN
        v := array_append(v, 'JQX_HOLDER: a job''s worker does not match its status (or an OFFLINE worker holds a RUNNING job).');
    END IF;
    IF EXISTS (
        SELECT 1 FROM jobs j
        LEFT JOIN (SELECT job_id, count(*) AS n, count(DISTINCT attempt_no) AS nd, max(attempt_no) AS mx,
                          count(*) FILTER (WHERE outcome = 'RUNNING') AS nr,
                          max(worker_id) FILTER (WHERE outcome = 'RUNNING') AS rw
                   FROM job_attempts GROUP BY job_id) a ON a.job_id = j.job_id
        WHERE COALESCE(a.n, 0) <> j.attempts OR COALESCE(a.nd, 0) <> j.attempts OR COALESCE(a.mx, 0) <> j.attempts
           OR COALESCE(a.nr, 0) <> CASE WHEN j.status = 'RUNNING' THEN 1 ELSE 0 END
           OR (j.status = 'RUNNING' AND a.rw IS DISTINCT FROM j.worker_id)
    ) THEN
        v := array_append(v, 'JQX_ATTEMPTS: a job''s attempts differ from its attempt rows (or its RUNNING attempt).');
    END IF;
    IF EXISTS (
        SELECT 1 FROM jobs j JOIN queues q ON q.queue_id = j.queue_id
        WHERE j.attempts > q.max_attempts OR (j.status = 'QUEUED' AND j.attempts >= q.max_attempts)
    ) THEN
        v := array_append(v, 'JQX_MAX_ATTEMPTS: a job was claimed too often, or waits although its attempts are used up.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM job_dependencies d JOIN jobs c ON c.job_id = d.job_id JOIN jobs p ON p.job_id = d.depends_on
        WHERE (c.attempts > 0 AND p.status <> 'SUCCEEDED') OR c.tenant_id <> p.tenant_id OR c.job_id = p.job_id
    ) THEN
        v := array_append(v, 'JQX_DEPENDENCY: a job started before all its parent jobs succeeded (or depends on another tenant''s job).');
    END IF;
    IF EXISTS (
        SELECT 1 FROM job_dependencies d JOIN jobs c ON c.job_id = d.job_id JOIN jobs p ON p.job_id = d.depends_on
        WHERE c.status = 'QUEUED' AND p.status IN ('CANCELLED', 'DEAD')
    ) THEN
        v := array_append(v, 'JQX_ORPHAN: a QUEUED job waits for a job that was cancelled or is dead.');
    END IF;
    IF EXISTS (SELECT 1 FROM jobs GROUP BY queue_id, queue_seq HAVING count(*) > 1)
       OR EXISTS (SELECT 1 FROM jobs j JOIN queues q ON q.queue_id = j.queue_id WHERE j.queue_seq >= q.next_seq) THEN
        v := array_append(v, 'JQX_QUEUE_SEQ: two jobs share a queue position, or a position was not taken from the queue counter.');
    END IF;
    IF EXISTS (SELECT 1 FROM job_batches GROUP BY tenant_id, batch_no HAVING count(*) > 1)
       OR EXISTS (SELECT 1 FROM job_batches b JOIN tenants t ON t.tenant_id = b.tenant_id WHERE b.batch_no >= t.next_batch_no)
       OR EXISTS (
           SELECT 1 FROM job_batches b
           LEFT JOIN (SELECT tenant_id, batch_no, count(*) AS n FROM
                        (SELECT tenant_id, batch_no FROM jobs WHERE batch_no IS NOT NULL
                         UNION ALL SELECT tenant_id, batch_no FROM jobs_archive WHERE batch_no IS NOT NULL) x
                      GROUP BY tenant_id, batch_no) c ON c.tenant_id = b.tenant_id AND c.batch_no = b.batch_no
           WHERE COALESCE(c.n, 0) <> b.job_count)
       OR EXISTS (
           SELECT 1 FROM jobs j WHERE j.batch_no IS NOT NULL
             AND NOT EXISTS (SELECT 1 FROM job_batches b WHERE b.tenant_id = j.tenant_id AND b.batch_no = j.batch_no)) THEN
        v := array_append(v, 'JQX_BATCH: batch numbers are duplicated, not taken from the tenant counter, or do not match their jobs.');
    END IF;
    IF EXISTS (SELECT 1 FROM tenants WHERE credits < 0) THEN
        v := array_append(v, 'JQX_CREDITS_NEGATIVE: a tenant has negative credits.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM tenants t
        LEFT JOIN (SELECT tenant_id, sum(delta) AS s FROM credit_ledger GROUP BY tenant_id) l ON l.tenant_id = t.tenant_id
        WHERE t.credits <> COALESCE(l.s, 0)
    ) THEN
        v := array_append(v, 'JQX_CREDITS_LEDGER: a tenant''s credits differ from its credit ledger.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM tenant_usage u
        FULL JOIN (SELECT tenant_id, queue_id, count(*) FILTER (WHERE reason = 'CLAIM') AS n, -sum(delta) AS used
                   FROM credit_ledger WHERE reason IN ('CLAIM', 'REFUND') GROUP BY tenant_id, queue_id) l
               ON l.tenant_id = u.tenant_id AND l.queue_id = u.queue_id
        WHERE u.tenant_id IS NULL OR COALESCE(l.n, 0) <> u.claims OR COALESCE(l.used, 0) <> u.credits_used
    ) THEN
        v := array_append(v, 'JQX_USAGE: tenant usage differs from the claims and refunds in the credit ledger.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM jobs j FULL JOIN dead_letters d ON d.job_id = j.job_id
        WHERE (j.status = 'DEAD') IS DISTINCT FROM (d.job_id IS NOT NULL)
           OR (d.job_id IS NOT NULL AND (d.attempts <> j.attempts OR d.tenant_id <> j.tenant_id OR d.queue_id <> j.queue_id))
    ) THEN
        v := array_append(v, 'JQX_DEAD_LETTER: a DEAD job and the dead-letter table do not match.');
    END IF;
    IF EXISTS (SELECT 1 FROM jobs j JOIN jobs_archive a ON a.job_id = j.job_id) THEN
        v := array_append(v, 'JQX_ARCHIVE: a job is both active and archived.');
    END IF;
    IF EXISTS (SELECT 1 FROM jobs j JOIN tenants t ON t.tenant_id = j.tenant_id WHERE t.is_suspended AND j.status = 'QUEUED') THEN
        v := array_append(v, 'JQX_SUSPENDED: a suspended tenant has a QUEUED job.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM workers w
        LEFT JOIN (SELECT worker_id, count(*) AS n FROM job_events WHERE event = 'CLAIMED' GROUP BY worker_id) e
               ON e.worker_id = w.worker_id
        WHERE w.jobs_claimed <> COALESCE(e.n, 0)
    ) OR EXISTS (
        SELECT 1 FROM tenants t
        LEFT JOIN (SELECT tenant_id, count(*) AS n FROM
                     (SELECT tenant_id FROM jobs UNION ALL SELECT tenant_id FROM jobs_archive) x GROUP BY tenant_id) c
               ON c.tenant_id = t.tenant_id
        WHERE t.jobs_submitted <> COALESCE(c.n, 0)
    ) THEN
        v := array_append(v, 'JQX_COUNTERS: a worker''s jobs_claimed or a tenant''s jobs_submitted differs from its jobs.');
    END IF;
    RETURN jsonb_build_object('passed', cardinality(v) = 0, 'violations', to_jsonb(v));
END;
$$ LANGUAGE plpgsql;
