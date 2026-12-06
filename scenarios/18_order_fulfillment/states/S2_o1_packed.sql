-- Alternative state: order O-1 is already packed.
UPDATE orders SET status = 'PACKED' WHERE order_no = 'O-1';
INSERT INTO status_history (order_no, old_status, new_status) VALUES ('O-1', 'PAID', 'PACKED');
