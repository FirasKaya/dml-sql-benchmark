-- Scenario 14: Web Shop with Gift Cards, Coupons and Loyalty Points
-- Schema Definition (this file is shown to the model; source and design: build_family.py)

DROP TABLE IF EXISTS card_transactions CASCADE;
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS loyalty CASCADE;
DROP TABLE IF EXISTS coupons CASCADE;
DROP TABLE IF EXISTS gift_cards CASCADE;
DROP TABLE IF EXISTS products CASCADE;

CREATE TABLE products (
    sku    VARCHAR(10) PRIMARY KEY,
    name   VARCHAR(30) NOT NULL,
    price  NUMERIC(8, 2) NOT NULL,
    stock  INT NOT NULL
);

CREATE TABLE gift_cards (
    card_code  VARCHAR(10) PRIMARY KEY,
    balance    NUMERIC(10, 2) NOT NULL
);

CREATE TABLE coupons (
    coupon_code  VARCHAR(12) PRIMARY KEY,
    percent_off  INT NOT NULL,
    max_uses     INT NOT NULL,
    used_count   INT NOT NULL
);

CREATE TABLE loyalty (
    customer_name  VARCHAR(40) PRIMARY KEY,
    points         INT NOT NULL
);

CREATE TABLE orders (
    order_id       SERIAL PRIMARY KEY,
    customer_name  VARCHAR(40) NOT NULL,
    total          NUMERIC(10, 2) NOT NULL,     -- amount paid after the coupon discount
    coupon_code    VARCHAR(12) REFERENCES coupons (coupon_code),
    card_code      VARCHAR(10) REFERENCES gift_cards (card_code)
);

CREATE TABLE order_items (
    order_id  INT NOT NULL REFERENCES orders (order_id),
    sku       VARCHAR(10) NOT NULL REFERENCES products (sku),
    qty       INT NOT NULL,
    PRIMARY KEY (order_id, sku)
);

CREATE TABLE card_transactions (
    tx_id      SERIAL PRIMARY KEY,
    card_code  VARCHAR(10) NOT NULL REFERENCES gift_cards (card_code),
    amount     NUMERIC(10, 2) NOT NULL,         -- positive = money loaded, negative = money spent
    kind       VARCHAR(10) NOT NULL CHECK (kind IN ('LOAD', 'TOP_UP', 'PURCHASE'))
);
