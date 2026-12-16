-- Alternative state: the invoices queue is paused (claims from it are refused; submissions are still accepted).
UPDATE queues SET is_paused = TRUE WHERE queue_name = 'invoices';
