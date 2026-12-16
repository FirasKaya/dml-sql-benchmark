-- Scenario 01: Inventory Management & Stock Tracking
-- Reset Script (Executed before each candidate evaluation)

TRUNCATE TABLE orders, products RESTART IDENTITY CASCADE;

INSERT INTO products (id, sku, name, price, stock) VALUES
(1, 'PHONE-15PRO', 'iPhone 15 Pro', 1200.00, 1),
(2, 'LAPTOP-M3', 'MacBook Air M3', 1500.00, 5),
(3, 'HEADPHONE-P2', 'AirPods Pro 2', 250.00, 10);

SELECT setval('products_id_seq', (SELECT MAX(id) FROM products));
