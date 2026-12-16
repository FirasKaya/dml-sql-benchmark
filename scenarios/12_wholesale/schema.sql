-- Scenario 12: Wholesale Order Processing
-- Schema Definition (this file is shown to the model; source and design: build_family.py)

DROP TABLE IF EXISTS payments CASCADE;
DROP TABLE IF EXISTS order_lines CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS stock CASCADE;
DROP TABLE IF EXISTS items CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS districts CASCADE;

CREATE TABLE districts (
    district_id    INT PRIMARY KEY,
    district_name  VARCHAR(20) UNIQUE NOT NULL,
    next_order_no  INT NOT NULL,                 -- number of the district's next order
    ytd            NUMERIC(12, 2) NOT NULL       -- payments received in the district this year
);

CREATE TABLE customers (
    customer_id    INT PRIMARY KEY,
    district_id    INT NOT NULL REFERENCES districts (district_id),
    full_name      VARCHAR(40) UNIQUE NOT NULL,
    balance        NUMERIC(12, 2) NOT NULL,      -- delivered goods minus payments
    ytd_payment    NUMERIC(12, 2) NOT NULL,
    payment_cnt    INT NOT NULL,
    delivery_cnt   INT NOT NULL
);

CREATE TABLE items (
    item_id    INT PRIMARY KEY,
    item_name  VARCHAR(30) NOT NULL,
    price      NUMERIC(8, 2) NOT NULL
);

CREATE TABLE stock (
    item_id    INT PRIMARY KEY REFERENCES items (item_id),
    quantity   INT NOT NULL,
    ytd        INT NOT NULL,                     -- units ordered this year
    order_cnt  INT NOT NULL                      -- order lines that used this item
);

CREATE TABLE orders (
    district_id  INT NOT NULL REFERENCES districts (district_id),
    order_no     INT NOT NULL,
    customer_id  INT NOT NULL REFERENCES customers (customer_id),
    line_count   INT NOT NULL,
    carrier_id   INT,                            -- NULL until the order is delivered
    PRIMARY KEY (district_id, order_no)
);

CREATE TABLE order_lines (
    district_id  INT NOT NULL,
    order_no     INT NOT NULL,
    line_no      INT NOT NULL,
    item_id      INT NOT NULL REFERENCES items (item_id),
    quantity     INT NOT NULL,
    amount       NUMERIC(10, 2) NOT NULL,
    delivered    BOOLEAN NOT NULL,
    PRIMARY KEY (district_id, order_no, line_no),
    FOREIGN KEY (district_id, order_no) REFERENCES orders (district_id, order_no)
);

CREATE TABLE payments (
    payment_id   SERIAL PRIMARY KEY,
    customer_id  INT NOT NULL REFERENCES customers (customer_id),
    district_id  INT NOT NULL REFERENCES districts (district_id),
    amount       NUMERIC(10, 2) NOT NULL
);
