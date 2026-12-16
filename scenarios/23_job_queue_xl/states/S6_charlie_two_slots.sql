-- Alternative state: worker charlie may hold two RUNNING jobs.
UPDATE workers SET max_running = 2 WHERE worker_name = 'charlie';
