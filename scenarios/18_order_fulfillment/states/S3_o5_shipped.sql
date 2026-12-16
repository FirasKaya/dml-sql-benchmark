-- Alternative state: order O-5 has been shipped.
UPDATE orders SET status = 'SHIPPED', tracking_no = 'TRK-500' WHERE order_no = 'O-5';
UPDATE inventory SET on_hand = on_hand - 1, reserved = reserved - 1 WHERE sku = 'LAMP';
INSERT INTO status_history (order_no, old_status, new_status) VALUES ('O-5', 'PACKED', 'SHIPPED');
