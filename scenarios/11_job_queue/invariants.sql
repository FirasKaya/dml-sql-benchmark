-- Scenario 11: Background Job Queue
-- Invariant (Application Domain Rule) Validation Functions

CREATE OR REPLACE FUNCTION check_job_queue_rules()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    IF EXISTS (
        SELECT 1 FROM workers w
        WHERE (SELECT count(*) FROM jobs j WHERE j.worker_id = w.worker_id AND j.status = 'RUNNING') > w.max_active
    ) THEN
        v_violations := array_append(v_violations, 'JOB_WORKER_LIMIT: a worker holds more RUNNING jobs than max_active.');
    END IF;

    IF EXISTS (SELECT 1 FROM jobs WHERE status = 'RUNNING' AND worker_id IS NULL) THEN
        v_violations := array_append(v_violations, 'JOB_RUNNING_WITHOUT_WORKER: a RUNNING job has no worker.');
    END IF;

    IF EXISTS (SELECT 1 FROM jobs WHERE status IN ('QUEUED', 'CANCELLED') AND worker_id IS NOT NULL) THEN
        v_violations := array_append(v_violations, 'JOB_WAITING_WITH_WORKER: a QUEUED or CANCELLED job still has a worker.');
    END IF;

    IF EXISTS (SELECT 1 FROM jobs WHERE attempts > 3) THEN
        v_violations := array_append(v_violations, 'JOB_ATTEMPTS: a job was claimed more than three times.');
    END IF;

    IF EXISTS (
        SELECT 1 FROM jobs j JOIN workers w ON w.worker_id = j.worker_id
        WHERE j.status = 'RUNNING' AND NOT w.is_active
    ) THEN
        v_violations := array_append(v_violations, 'JOB_INACTIVE_WORKER: an inactive worker holds a RUNNING job.');
    END IF;

    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;
