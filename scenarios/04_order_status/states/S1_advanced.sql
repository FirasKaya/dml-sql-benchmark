-- State S1 (orders one step further): ORD-1001 PAID, ORD-1002 PROCESSING, ORD-1003 SHIPPED, ORD-1004 DELIVERED.
-- ambiguous: ORD-R1 (ORD-1003 is already SHIPPED with another tracking number; replacing the tracking number and keeping it unchanged are both defensible)
UPDATE orders SET status = 'PAID' WHERE order_number = 'ORD-1001';
UPDATE orders SET status = 'PROCESSING' WHERE order_number = 'ORD-1002';
UPDATE orders SET status = 'SHIPPED', tracking_number = 'TRK-30000003' WHERE order_number = 'ORD-1003';
UPDATE orders SET status = 'DELIVERED' WHERE order_number = 'ORD-1004';
