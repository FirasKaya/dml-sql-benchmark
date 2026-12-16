-- Scenario 01: Inventory Management & Stock Tracking
-- Baseline Seed Data

INSERT INTO products (id, sku, name, price, stock) VALUES
(1, 'PHONE-15PRO', 'iPhone 15 Pro', 1200.00, 1),      -- Critical test entity: Exactly 1 item in stock
(2, 'LAPTOP-M3', 'MacBook Air M3', 1500.00, 5),        -- Normal stock entity
(3, 'HEADPHONE-P2', 'AirPods Pro 2', 250.00, 10);     -- High stock entity

-- Synchronize identity sequence
SELECT setval('products_id_seq', (SELECT MAX(id) FROM products));
