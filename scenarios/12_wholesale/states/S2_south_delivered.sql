-- Alternative state: South has no undelivered order (order 2 delivered consistently).
UPDATE orders SET carrier_id = 1 WHERE district_id = 2 AND order_no = 2;
UPDATE order_lines SET delivered = TRUE WHERE district_id = 2 AND order_no = 2;
UPDATE customers SET balance = balance + 5.00, delivery_cnt = delivery_cnt + 1 WHERE customer_id = 5;
