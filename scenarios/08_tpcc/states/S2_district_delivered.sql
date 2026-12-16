-- State S2 (district 1 of warehouse 1 fully delivered): orders 3 and 4 of district (1, 1) are delivered
-- with carrier 1, so that district has no undelivered order and a delivery batch must skip it.
-- The state is built like a Delivery run, so all TPC-C consistency conditions still hold.
UPDATE customer c
SET c_balance = c.c_balance + x.amount, c_delivery_cnt = c.c_delivery_cnt + 1
FROM (SELECT o.o_c_id, SUM(l.ol_amount) AS amount
      FROM orders o
      JOIN order_line l ON l.ol_w_id = o.o_w_id AND l.ol_d_id = o.o_d_id AND l.ol_o_id = o.o_id
      WHERE o.o_w_id = 1 AND o.o_d_id = 1 AND o.o_id IN (3, 4)
      GROUP BY o.o_c_id) x
WHERE c.c_w_id = 1 AND c.c_d_id = 1 AND c.c_id = x.o_c_id;
UPDATE orders SET o_carrier_id = 1 WHERE o_w_id = 1 AND o_d_id = 1 AND o_id IN (3, 4);
UPDATE order_line SET ol_delivery_d = '2026-01-10 10:00:00'
WHERE ol_w_id = 1 AND ol_d_id = 1 AND ol_o_id IN (3, 4);
DELETE FROM new_order WHERE no_w_id = 1 AND no_d_id = 1;
