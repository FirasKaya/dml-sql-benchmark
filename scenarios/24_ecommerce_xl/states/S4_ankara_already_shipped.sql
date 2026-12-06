-- Alternative state: every open order of the Ankara warehouse has already been shipped.
INSERT INTO order_status_history (order_id, old_status, new_status)
SELECT order_id, 'PLACED', 'SHIPPED' FROM orders WHERE warehouse_code = 'ANK' AND status = 'PLACED' ORDER BY order_id;
UPDATE orders SET status = 'SHIPPED' WHERE warehouse_code = 'ANK' AND status = 'PLACED';
