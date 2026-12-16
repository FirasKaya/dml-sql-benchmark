-- Alternative state: every pending order of Mamak (Ankara centre, region 3) was delivered on day 30 by carrier 1,
-- so a delivery of the Ankara centre must skip Mamak. Built like a Delivery run: all consistency conditions hold.
UPDATE pharmacies p SET balance = p.balance + x.amount, delivery_cnt = p.delivery_cnt + x.n
FROM (SELECT o.pharmacy_id, sum(l.amount) AS amount, count(DISTINCT o.order_no) AS n
      FROM pending_orders n
      JOIN orders o ON o.centre_id = n.centre_id AND o.region_id = n.region_id AND o.order_no = n.order_no
      JOIN order_lines l ON l.centre_id = o.centre_id AND l.region_id = o.region_id AND l.order_no = o.order_no
      WHERE n.centre_id = 1 AND n.region_id = 3
      GROUP BY o.pharmacy_id) x
WHERE p.centre_id = 1 AND p.region_id = 3 AND p.pharmacy_id = x.pharmacy_id;
UPDATE orders o SET carrier_id = 1
FROM pending_orders n
WHERE n.centre_id = 1 AND n.region_id = 3 AND o.centre_id = 1 AND o.region_id = 3 AND o.order_no = n.order_no;
UPDATE order_lines l SET delivery_day = 30
FROM pending_orders n
WHERE n.centre_id = 1 AND n.region_id = 3 AND l.centre_id = 1 AND l.region_id = 3 AND l.order_no = n.order_no;
DELETE FROM pending_orders WHERE centre_id = 1 AND region_id = 3;
