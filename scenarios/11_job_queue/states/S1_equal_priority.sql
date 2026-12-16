-- Alternative state: all queued 'emails' jobs have the same priority (order by created_seq only).
UPDATE jobs SET priority = 5 WHERE queue = 'emails' AND status = 'QUEUED';
