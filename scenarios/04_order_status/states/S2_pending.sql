-- State S2 (early stage): ORD-1002, ORD-1003 and ORD-1008 are still PENDING.
UPDATE orders SET status = 'PENDING' WHERE order_number IN ('ORD-1002', 'ORD-1003', 'ORD-1008');
