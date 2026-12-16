-- State S3 (terminal orders): ORD-1001 and ORD-1003 CANCELLED, ORD-1002 REFUNDED, ORD-1008 DELIVERED.
UPDATE orders SET status = 'CANCELLED' WHERE order_number IN ('ORD-1001', 'ORD-1003');
UPDATE orders SET status = 'REFUNDED' WHERE order_number = 'ORD-1002';
UPDATE orders SET status = 'DELIVERED', tracking_number = 'TRK-80000008' WHERE order_number = 'ORD-1008';
