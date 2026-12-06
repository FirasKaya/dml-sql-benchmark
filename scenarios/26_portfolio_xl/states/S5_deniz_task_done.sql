-- Alternative state: Deniz Er finished one of his open tasks (4 open tasks left).
UPDATE tasks SET status = 'DONE'
WHERE task_id = (SELECT min(t.task_id) FROM tasks t JOIN employees e ON e.employee_id = t.assignee_id
                 WHERE e.email = 'deniz.er@firm.test' AND t.status IN ('TODO', 'IN_PROGRESS'));
