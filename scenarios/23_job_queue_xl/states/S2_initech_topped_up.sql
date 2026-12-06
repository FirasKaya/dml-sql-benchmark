-- Alternative state: initech bought 100 credits (enough for several payout claims).
UPDATE tenants SET credits = credits + 100 WHERE tenant_code = 'initech';
INSERT INTO credit_ledger (tenant_id, delta, reason, job_id, queue_id)
SELECT tenant_id, 100, 'TOP_UP', NULL, NULL FROM tenants WHERE tenant_code = 'initech';
