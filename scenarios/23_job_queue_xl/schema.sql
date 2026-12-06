-- Scenario 23: Multi-Tenant Job Queue (large data set)
-- Schema Definition (this file is shown to the model; source and design: build_family.py)

DROP TABLE IF EXISTS jobs_archive CASCADE;
DROP TABLE IF EXISTS dead_letters CASCADE;
DROP TABLE IF EXISTS tenant_usage CASCADE;
DROP TABLE IF EXISTS credit_ledger CASCADE;
DROP TABLE IF EXISTS job_events CASCADE;
DROP TABLE IF EXISTS job_batches CASCADE;
DROP TABLE IF EXISTS job_attempts CASCADE;
DROP TABLE IF EXISTS job_dependencies CASCADE;
DROP TABLE IF EXISTS jobs CASCADE;
DROP TABLE IF EXISTS scheduler CASCADE;
DROP TABLE IF EXISTS worker_queues CASCADE;
DROP TABLE IF EXISTS workers CASCADE;
DROP TABLE IF EXISTS queues CASCADE;
DROP TABLE IF EXISTS tenants CASCADE;

CREATE TABLE tenants (
    tenant_id      INT PRIMARY KEY,
    tenant_code    VARCHAR(20) NOT NULL UNIQUE,
    name           VARCHAR(60) NOT NULL,
    plan           VARCHAR(10) NOT NULL CHECK (plan IN ('FREE', 'TEAM', 'ENTERPRISE')),
    max_running    INT NOT NULL,      -- jobs of the tenant that may be RUNNING at the same time
    max_queued     INT NOT NULL,      -- limit on the tenant's QUEUED jobs when new jobs are submitted
    credits        INT NOT NULL,      -- remaining credits; every claim of a job costs the queue's cost
    next_batch_no  INT NOT NULL,      -- number given to the tenant's next batch submission
    jobs_submitted INT NOT NULL,      -- jobs submitted so far (single jobs and batch jobs)
    is_suspended   BOOLEAN NOT NULL
);

CREATE TABLE queues (
    queue_id      INT PRIMARY KEY,
    queue_name    VARCHAR(30) NOT NULL UNIQUE,
    is_paused     BOOLEAN NOT NULL,   -- a paused queue accepts new jobs, but no job is claimed from it
    max_attempts  INT NOT NULL,       -- how often a job of this queue may be claimed in total
    cost          INT NOT NULL,       -- credits charged to the tenant per claim
    next_seq      INT NOT NULL        -- position (queue_seq) given to the next job that enters the queue
);

CREATE TABLE workers (
    worker_id    INT PRIMARY KEY,
    worker_name  VARCHAR(30) NOT NULL UNIQUE,
    status       VARCHAR(10) NOT NULL CHECK (status IN ('ONLINE', 'DRAINING', 'OFFLINE')),
    max_running  INT NOT NULL,        -- jobs the worker may hold RUNNING at the same time
    jobs_claimed INT NOT NULL         -- jobs claimed by the worker so far
);

CREATE TABLE worker_queues (          -- the queues a worker takes jobs from
    worker_id  INT NOT NULL REFERENCES workers (worker_id),
    queue_id   INT NOT NULL REFERENCES queues (queue_id),
    PRIMARY KEY (worker_id, queue_id)
);

CREATE TABLE scheduler (              -- one row: the scheduler's logical clock
    clock_id      INT PRIMARY KEY CHECK (clock_id = 1),
    current_tick  INT NOT NULL
);

CREATE TABLE jobs (
    job_id         SERIAL PRIMARY KEY,
    tenant_id      INT NOT NULL REFERENCES tenants (tenant_id),
    queue_id       INT NOT NULL REFERENCES queues (queue_id),
    job_type       VARCHAR(30) NOT NULL,
    queue_seq      INT NOT NULL,      -- position in the queue (taken from queues.next_seq)
    priority       INT NOT NULL CHECK (priority BETWEEN 1 AND 9),   -- higher runs first
    status         VARCHAR(10) NOT NULL
                   CHECK (status IN ('QUEUED', 'RUNNING', 'SUCCEEDED', 'FAILED', 'DEAD', 'CANCELLED')),
    worker_id      INT REFERENCES workers (worker_id),   -- the worker that holds or last held the job
    attempts       INT NOT NULL,      -- number of claims so far
    enqueued_tick  INT NOT NULL,      -- scheduler tick at submission
    deadline_tick  INT,               -- the job must start before this tick (NULL = no deadline)
    batch_no       INT                -- the tenant's batch number (NULL = submitted alone)
);
CREATE INDEX jobs_queue_ready_idx ON jobs (queue_id, status, priority DESC, queue_seq);
CREATE INDEX jobs_tenant_status_idx ON jobs (tenant_id, status);
CREATE INDEX jobs_worker_status_idx ON jobs (worker_id, status);
CREATE INDEX jobs_status_deadline_idx ON jobs (status, deadline_tick);
CREATE INDEX jobs_status_enqueued_idx ON jobs (status, enqueued_tick);

CREATE TABLE job_dependencies (       -- job_id may start only after depends_on has SUCCEEDED
    job_id      INT NOT NULL REFERENCES jobs (job_id),
    depends_on  INT NOT NULL REFERENCES jobs (job_id),
    PRIMARY KEY (job_id, depends_on)
);
CREATE INDEX job_dependencies_parent_idx ON job_dependencies (depends_on);

CREATE TABLE job_attempts (
    attempt_id       SERIAL PRIMARY KEY,
    job_id           INT NOT NULL REFERENCES jobs (job_id),
    attempt_no       INT NOT NULL,    -- 1 for the first claim of the job, 2 for the second, ...
    worker_id        INT NOT NULL REFERENCES workers (worker_id),
    outcome          VARCHAR(10) NOT NULL CHECK (outcome IN ('RUNNING', 'SUCCEEDED', 'FAILED', 'LOST')),
    credits_charged  INT NOT NULL
);
CREATE INDEX job_attempts_job_idx ON job_attempts (job_id);

CREATE TABLE job_batches (
    batch_id   SERIAL PRIMARY KEY,
    tenant_id  INT NOT NULL REFERENCES tenants (tenant_id),
    batch_no   INT NOT NULL,          -- per tenant: 1, 2, 3, ...
    queue_id   INT NOT NULL REFERENCES queues (queue_id),
    job_count  INT NOT NULL
);
CREATE INDEX job_batches_tenant_idx ON job_batches (tenant_id);

CREATE TABLE job_events (             -- history; kept when a job is archived
    event_id   SERIAL PRIMARY KEY,
    job_id     INT NOT NULL,
    event      VARCHAR(14) NOT NULL
               CHECK (event IN ('ENQUEUED', 'CLAIMED', 'SUCCEEDED', 'FAILED', 'RETRY', 'REQUEUED', 'DEAD',
                                'CANCELLED', 'EXPIRED', 'REPRIORITISED', 'MOVED', 'ARCHIVED')),
    worker_id  INT REFERENCES workers (worker_id)
);
CREATE INDEX job_events_job_idx ON job_events (job_id);

CREATE TABLE credit_ledger (
    entry_id   SERIAL PRIMARY KEY,
    tenant_id  INT NOT NULL REFERENCES tenants (tenant_id),
    delta      INT NOT NULL,          -- credits added (positive) or charged (negative)
    reason     VARCHAR(10) NOT NULL CHECK (reason IN ('INITIAL', 'TOP_UP', 'CLAIM', 'REFUND')),
    job_id     INT,                   -- the job of a CLAIM or REFUND
    queue_id   INT REFERENCES queues (queue_id)
);
CREATE INDEX credit_ledger_tenant_idx ON credit_ledger (tenant_id);

CREATE TABLE tenant_usage (
    tenant_id     INT NOT NULL REFERENCES tenants (tenant_id),
    queue_id      INT NOT NULL REFERENCES queues (queue_id),
    claims        INT NOT NULL,
    credits_used  INT NOT NULL,
    succeeded     INT NOT NULL,
    failed        INT NOT NULL,
    PRIMARY KEY (tenant_id, queue_id)
);

CREATE TABLE dead_letters (
    job_id     INT PRIMARY KEY REFERENCES jobs (job_id),
    tenant_id  INT NOT NULL REFERENCES tenants (tenant_id),
    queue_id   INT NOT NULL REFERENCES queues (queue_id),
    attempts   INT NOT NULL,
    reason     VARCHAR(20) NOT NULL CHECK (reason IN ('ATTEMPTS_EXHAUSTED', 'WORKER_LOST', 'BURIED'))
);

CREATE TABLE jobs_archive (
    job_id         INT PRIMARY KEY,
    tenant_id      INT NOT NULL REFERENCES tenants (tenant_id),
    queue_id       INT NOT NULL REFERENCES queues (queue_id),
    job_type       VARCHAR(30) NOT NULL,
    queue_seq      INT NOT NULL,
    priority       INT NOT NULL,
    attempts       INT NOT NULL,
    enqueued_tick  INT NOT NULL,
    batch_no       INT,
    archived_tick  INT NOT NULL
);
