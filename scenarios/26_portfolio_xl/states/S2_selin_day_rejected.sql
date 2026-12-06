-- Alternative state: one 12-hour November timesheet of Selin Oz was rejected (she has 138 counted hours in 2026-11).
UPDATE timesheets SET status = 'REJECTED'
WHERE timesheet_id = (SELECT min(s.timesheet_id) FROM timesheets s JOIN employees e ON e.employee_id = s.employee_id
                      WHERE e.email = 'selin.oz@firm.test' AND s.period = '2026-11' AND s.status = 'SUBMITTED'
                        AND s.hours = 12);
