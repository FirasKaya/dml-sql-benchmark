-- Scenario 24: Multi-Warehouse Web Shop (large data set)
-- Schema Definition (this file is shown to the model; source and design: build_family.py)

DROP TABLE IF EXISTS stock_movements CASCADE;
DROP TABLE IF EXISTS order_status_history CASCADE;
DROP TABLE IF EXISTS loyalty_events CASCADE;
DROP TABLE IF EXISTS loyalty CASCADE;
DROP TABLE IF EXISTS card_transactions CASCADE;
DROP TABLE IF EXISTS coupon_redemptions CASCADE;
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS coupons CASCADE;
DROP TABLE IF EXISTS gift_cards CASCADE;
DROP TABLE IF EXISTS inventory CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS categories CASCADE;
DROP TABLE IF EXISTS warehouses CASCADE;
DROP TABLE IF EXISTS customers CASCADE;

CREATE TABLE customers (
    customer_id  INT PRIMARY KEY,
    email        VARCHAR(60) NOT NULL UNIQUE,
    full_name    VARCHAR(60) NOT NULL,              -- not unique
    tier         VARCHAR(10) NOT NULL CHECK (tier IN ('STANDARD', 'SILVER', 'GOLD')),
    city         VARCHAR(30) NOT NULL,
    is_blocked   BOOLEAN NOT NULL
);

CREATE TABLE warehouses (
    warehouse_code  VARCHAR(5) PRIMARY KEY,
    city            VARCHAR(30) NOT NULL UNIQUE
);

CREATE TABLE categories (
    category_id  INT PRIMARY KEY,
    name         VARCHAR(30) NOT NULL UNIQUE,
    returnable   BOOLEAN NOT NULL
);

CREATE TABLE products (
    sku          VARCHAR(12) PRIMARY KEY,
    name         VARCHAR(60) NOT NULL,
    category_id  INT NOT NULL REFERENCES categories (category_id),
    price        NUMERIC(10, 2) NOT NULL,
    is_active    BOOLEAN NOT NULL
);
CREATE INDEX products_category_idx ON products (category_id);

CREATE TABLE inventory (
    warehouse_code  VARCHAR(5) NOT NULL REFERENCES warehouses (warehouse_code),
    sku             VARCHAR(12) NOT NULL REFERENCES products (sku),
    on_hand         INT NOT NULL,
    PRIMARY KEY (warehouse_code, sku)
);
CREATE INDEX inventory_sku_idx ON inventory (sku);

CREATE TABLE gift_cards (
    card_code  VARCHAR(12) PRIMARY KEY,
    owner_id   INT REFERENCES customers (customer_id),   -- NULL = anonymous card, usable by anyone
    balance    NUMERIC(10, 2) NOT NULL,
    is_frozen  BOOLEAN NOT NULL
);
CREATE INDEX gift_cards_owner_idx ON gift_cards (owner_id);

CREATE TABLE coupons (
    coupon_code   VARCHAR(12) PRIMARY KEY,
    percent_off   INT NOT NULL,
    min_subtotal  NUMERIC(10, 2) NOT NULL,
    max_uses      INT NOT NULL,
    used_count    INT NOT NULL,
    gold_only     BOOLEAN NOT NULL,
    is_active     BOOLEAN NOT NULL
);

CREATE TABLE orders (
    order_id        SERIAL PRIMARY KEY,
    customer_id     INT NOT NULL REFERENCES customers (customer_id),
    warehouse_code  VARCHAR(5) NOT NULL REFERENCES warehouses (warehouse_code),
    status          VARCHAR(10) NOT NULL CHECK (status IN ('PLACED', 'SHIPPED', 'CANCELLED', 'RETURNED')),
    subtotal        NUMERIC(10, 2) NOT NULL,           -- sum of qty * unit_price
    discount        NUMERIC(10, 2) NOT NULL,           -- coupon discount
    total           NUMERIC(10, 2) NOT NULL,           -- subtotal - discount (amount paid)
    coupon_code     VARCHAR(12) REFERENCES coupons (coupon_code),
    card_code       VARCHAR(12) REFERENCES gift_cards (card_code)   -- NULL = paid at the till
);
CREATE INDEX orders_customer_idx ON orders (customer_id);
CREATE INDEX orders_wh_status_idx ON orders (warehouse_code, status);

CREATE TABLE order_items (
    order_id    INT NOT NULL REFERENCES orders (order_id),
    sku         VARCHAR(12) NOT NULL REFERENCES products (sku),
    qty         INT NOT NULL,
    unit_price  NUMERIC(10, 2) NOT NULL,               -- price at the time of the order
    PRIMARY KEY (order_id, sku)
);
CREATE INDEX order_items_sku_idx ON order_items (sku);

CREATE TABLE coupon_redemptions (
    coupon_code  VARCHAR(12) NOT NULL REFERENCES coupons (coupon_code),
    customer_id  INT NOT NULL REFERENCES customers (customer_id),
    order_id     INT NOT NULL REFERENCES orders (order_id),
    PRIMARY KEY (coupon_code, customer_id)
);

CREATE TABLE card_transactions (
    tx_id      SERIAL PRIMARY KEY,
    card_code  VARCHAR(12) NOT NULL REFERENCES gift_cards (card_code),
    order_id   INT REFERENCES orders (order_id),
    amount     NUMERIC(10, 2) NOT NULL,              -- positive = money in, negative = money out
    kind       VARCHAR(10) NOT NULL
               CHECK (kind IN ('LOAD', 'TOP_UP', 'PURCHASE', 'REFUND', 'MERGE_OUT', 'MERGE_IN', 'POINTS'))
);
CREATE INDEX card_transactions_card_idx ON card_transactions (card_code);

CREATE TABLE loyalty (
    customer_id  INT PRIMARY KEY REFERENCES customers (customer_id),
    points       INT NOT NULL
);

CREATE TABLE loyalty_events (
    event_id     SERIAL PRIMARY KEY,
    customer_id  INT NOT NULL REFERENCES customers (customer_id),
    delta        INT NOT NULL,                       -- points added (positive) or removed (negative)
    reason       VARCHAR(10) NOT NULL CHECK (reason IN ('ORDER', 'CANCEL', 'RETURN', 'REDEEM', 'FORFEIT')),
    order_id     INT REFERENCES orders (order_id)
);
CREATE INDEX loyalty_events_customer_idx ON loyalty_events (customer_id);
CREATE INDEX loyalty_events_order_idx ON loyalty_events (order_id);

CREATE TABLE order_status_history (
    hist_id     SERIAL PRIMARY KEY,
    order_id    INT NOT NULL REFERENCES orders (order_id),
    old_status  VARCHAR(10),                         -- NULL for the first row of an order
    new_status  VARCHAR(10) NOT NULL
);
CREATE INDEX order_status_history_order_idx ON order_status_history (order_id);

CREATE TABLE stock_movements (
    move_id  SERIAL PRIMARY KEY,
    sku      VARCHAR(12) NOT NULL REFERENCES products (sku),
    from_wh  VARCHAR(5) REFERENCES warehouses (warehouse_code),
    to_wh    VARCHAR(5) REFERENCES warehouses (warehouse_code),   -- NULL = written off
    qty      INT NOT NULL
);
