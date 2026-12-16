-- Alternative state: worker alpha is draining (it finishes its jobs but claims no new ones).
UPDATE workers SET status = 'DRAINING' WHERE worker_name = 'alpha';
