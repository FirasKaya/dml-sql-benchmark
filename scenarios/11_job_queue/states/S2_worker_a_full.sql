-- Alternative state: worker-a already holds two RUNNING jobs (its limit).
UPDATE jobs SET status = 'RUNNING', worker_id = 1, attempts = 1 WHERE job_id = 5;
