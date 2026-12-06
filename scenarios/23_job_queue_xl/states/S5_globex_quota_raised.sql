-- Alternative state: globex upgraded and may run 4 jobs at the same time.
UPDATE tenants SET max_running = 4 WHERE tenant_code = 'globex';
