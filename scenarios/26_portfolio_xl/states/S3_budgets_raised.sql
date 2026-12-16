-- Alternative state: the budgets of PRJ-9013 and PRJ-9014 were raised by 5,000.00 each.
UPDATE projects SET budget = budget + 5000 WHERE project_code IN ('PRJ-9013', 'PRJ-9014');
