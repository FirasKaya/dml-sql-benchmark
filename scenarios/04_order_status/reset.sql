-- Scenario 04: Order Status State Machine Transitions
-- Reset Script (Executed before each candidate evaluation)

TRUNCATE TABLE order_status_history, order_items, orders, customers RESTART IDENTITY CASCADE;

INSERT INTO customers (id, name, email) VALUES
(1, 'Alice Smith', 'alice.smith@example.com'),
(2, 'Bob Jones', 'bob.jones@example.com'),
(3, 'Charlie Brown', 'charlie.brown@example.com'),
(4, 'Diana Prince', 'diana.prince@example.com'),
(5, 'Evan Wright', 'evan.wright@example.com');

INSERT INTO orders (id, order_number, customer_id, status, total_amount, shipping_address, tracking_number) VALUES
(1, 'ORD-1001', 1, 'PENDING', 150.00, '742 Evergreen Terrace, Springfield', NULL),
(2, 'ORD-1002', 2, 'PAID', 320.00, '221B Baker Street, London', NULL),
(3, 'ORD-1003', 1, 'PROCESSING', 89.99, '742 Evergreen Terrace, Springfield', NULL),
(4, 'ORD-1004', 3, 'SHIPPED', 450.00, '10 Downing Street, London', 'TRK-98765432'),
(5, 'ORD-1005', 4, 'DELIVERED', 120.00, '350 Fifth Avenue, New York', 'TRK-11223344'),
(6, 'ORD-1006', 2, 'CANCELLED', 210.00, '221B Baker Street, London', NULL),
(7, 'ORD-1007', 5, 'REFUNDED', 75.50, '42 Wallaby Way, Sydney', NULL),
(8, 'ORD-1008', 3, 'PROCESSING', 1200.00, '10 Downing Street, London', NULL);

INSERT INTO order_items (id, order_id, item_name, quantity, unit_price) VALUES
(1, 1, 'Wireless Keyboard', 1, 150.00),
(2, 2, 'Mechanical Keyboard', 1, 200.00),
(3, 2, 'Gaming Mouse', 1, 120.00),
(4, 3, 'USB-C Dock', 1, 89.99),
(5, 4, '4K Monitor', 1, 450.00),
(6, 5, 'Desk Mat', 2, 60.00),
(7, 6, 'Noise Cancelling Headphones', 1, 210.00),
(8, 7, 'Smart Light Bulb', 2, 37.75),
(9, 8, 'Ergonomic Chair', 1, 800.00),
(10, 8, 'Standing Desk Converter', 1, 400.00);

INSERT INTO order_status_history (id, order_id, old_status, new_status, change_reason, changed_at) VALUES
(1, 1, 'INITIAL', 'PENDING', 'Customer created checkout session', CURRENT_TIMESTAMP - INTERVAL '2 hours'),
(2, 2, 'PENDING', 'PAID', 'Stripe payment captured', CURRENT_TIMESTAMP - INTERVAL '5 hours'),
(3, 3, 'PAID', 'PROCESSING', 'Sent to fulfillment warehouse', CURRENT_TIMESTAMP - INTERVAL '3 hours'),
(4, 4, 'PROCESSING', 'SHIPPED', 'Dispatched via DHL Express', CURRENT_TIMESTAMP - INTERVAL '1 day'),
(5, 5, 'SHIPPED', 'DELIVERED', 'Delivered and signed by recipient', CURRENT_TIMESTAMP - INTERVAL '2 days'),
(6, 6, 'PENDING', 'CANCELLED', 'Cancelled by customer before payment', CURRENT_TIMESTAMP - INTERVAL '4 hours'),
(7, 7, 'PAID', 'REFUNDED', 'Inventory damaged prior to dispatch', CURRENT_TIMESTAMP - INTERVAL '6 hours'),
(8, 8, 'PAID', 'PROCESSING', 'Sent to fulfillment warehouse', CURRENT_TIMESTAMP - INTERVAL '1 hour');

SELECT setval('customers_id_seq', (SELECT MAX(id) FROM customers));
SELECT setval('orders_id_seq', (SELECT MAX(id) FROM orders));
SELECT setval('order_items_id_seq', (SELECT MAX(id) FROM order_items));
SELECT setval('order_status_history_id_seq', (SELECT MAX(id) FROM order_status_history));
