-- Alternative state: Kerem Acar also joined the warehouse system project PRJ-9002 (three members).
INSERT INTO project_members (project_code, employee_id)
SELECT 'PRJ-9002', employee_id FROM employees WHERE email = 'kerem.acar@firm.test';
