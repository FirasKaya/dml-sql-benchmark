-- Alternative state: the 'emails' queue has no queued job.
UPDATE jobs SET status = 'CANCELLED' WHERE queue = 'emails' AND status = 'QUEUED';
