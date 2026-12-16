-- Alternative state: the planned Bluefin POS upgrade (PRJ-9023) was deleted (Mira Sezer leads 3 open projects).
DELETE FROM project_members WHERE project_code = 'PRJ-9023';
DELETE FROM tasks WHERE project_code = 'PRJ-9023';
DELETE FROM projects WHERE project_code = 'PRJ-9023' AND status = 'PLANNED';
INSERT INTO audit_log (entity, entity_id, action) VALUES ('PROJECT', 'PRJ-9023', 'DELETED');
