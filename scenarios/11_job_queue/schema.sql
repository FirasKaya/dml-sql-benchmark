-- Scenario 11: Background Job Queue
-- Schema Definition (this file is shown to the model; source and design: build_family.py)

DROP TABLE IF EXISTS job_events CASCADE;
DROP TABLE IF EXISTS jobs CASCADE;
DROP TABLE IF EXISTS workers CASCADE;

CREATE TABLE workers (
    worker_id    INT PRIMARY KEY,
    worker_name  VARCHAR(30) UNIQUE NOT NULL,
    max_active   INT NOT NULL CHECK (max_active > 0),   -- RUNNING jobs a worker may hold at the same time
    is_active    BOOLEAN NOT NULL
);

CREATE TABLE jobs (
    job_id       INT PRIMARY KEY,
    queue        VARCHAR(20) NOT NULL,
    priority     INT NOT NULL,                          -- higher runs first
    created_seq  INT NOT NULL,                          -- creation order within the queue
    status       VARCHAR(10) NOT NULL CHECK (status IN ('QUEUED', 'RUNNING', 'DONE', 'FAILED', 'CANCELLED')),
    worker_id    INT REFERENCES workers (worker_id),    -- the worker that holds or last held the job
    attempts     INT NOT NULL CHECK (attempts >= 0),
    UNIQUE (queue, created_seq)
);

CREATE TABLE job_events (
    event_id   SERIAL PRIMARY KEY,
    job_id     INT NOT NULL REFERENCES jobs (job_id),
    worker_id  INT REFERENCES workers (worker_id),
    event      VARCHAR(10) NOT NULL CHECK (event IN ('CLAIMED', 'COMPLETED', 'RETRY', 'FAILED', 'CANCELLED'))
);
