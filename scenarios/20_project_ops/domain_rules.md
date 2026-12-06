1. Projects are identified by `code`, invoices by `invoice_no`, clients by `client_name`.
2. Budget review: every 'ACTIVE' project whose `spent` is more than 90% of its `budget` becomes 'AT_RISK', and every 'AT_RISK' project whose `spent` is at most 90% of its `budget` becomes 'ACTIVE'. Other projects do not change.
3. Archiving: a project can be archived (status 'ARCHIVED') only if all its tasks are done and none of its invoices is 'ISSUED' (unpaid); 'DRAFT' and 'ARCHIVED' projects cannot be archived. Otherwise nothing may change.
4. Adding a task: a new task (`done` = false; `task_id` is assigned automatically) can be added only to an 'ACTIVE' or 'AT_RISK' project.
5. Finishing tasks: marking tasks of a project as done sets `done` = true; tasks of other projects do not change.
6. Paying an invoice: an 'ISSUED' invoice becomes 'PAID'.
7. Deleting a project: only a 'DRAFT' project without tasks and invoices can be deleted; otherwise nothing may change.
8. `budget`, `spent`, the client of a project and invoice amounts never change in these requests.
