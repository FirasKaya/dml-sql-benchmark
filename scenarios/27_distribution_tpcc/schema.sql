-- Scenario 27: Medical-Supply Distribution Network
-- Schema Definition (this file is shown to the model; source and design: build_family.py)

DROP TABLE IF EXISTS order_lines CASCADE;
DROP TABLE IF EXISTS pending_orders CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS stock CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS payments CASCADE;
DROP TABLE IF EXISTS pharmacies CASCADE;
DROP TABLE IF EXISTS regions CASCADE;
DROP TABLE IF EXISTS centres CASCADE;

-- Distribution centres. Each centre serves 10 service regions.
CREATE TABLE centres (
    centre_id     INT PRIMARY KEY,
    name          VARCHAR(10) NOT NULL UNIQUE,
    tax           NUMERIC(4, 4) NOT NULL,       -- sales tax rate of the centre
    ytd           NUMERIC(12, 2) NOT NULL,      -- payments received at the centre this year
    business_day  INT NOT NULL                  -- current business day number of the centre
);

CREATE TABLE regions (
    centre_id      INT NOT NULL REFERENCES centres (centre_id),
    region_id      INT NOT NULL,                -- 1..10 within the centre
    name           VARCHAR(10) NOT NULL,        -- unique within the centre
    tax            NUMERIC(4, 4) NOT NULL,      -- sales tax rate of the region
    ytd            NUMERIC(12, 2) NOT NULL,     -- payments received in the region this year
    next_order_no  INT NOT NULL,                -- number the next order of the region gets
    PRIMARY KEY (centre_id, region_id),
    UNIQUE (centre_id, name)
);

-- Pharmacies (customers); a pharmacy is identified by (centre_id, region_id, pharmacy_id).
CREATE TABLE pharmacies (
    centre_id     INT NOT NULL,
    region_id     INT NOT NULL,
    pharmacy_id   INT NOT NULL,                 -- 1..300 within the region
    first_name    VARCHAR(16) NOT NULL,         -- owner's first name
    middle_name   CHAR(2) NOT NULL,
    last_name     VARCHAR(16) NOT NULL,         -- owner's family name (not unique)
    credit        CHAR(2) NOT NULL CHECK (credit IN ('GC', 'BC')),   -- good / bad credit
    credit_limit  NUMERIC(12, 2) NOT NULL,
    discount      NUMERIC(4, 4) NOT NULL,       -- discount rate on orders
    balance       NUMERIC(12, 2) NOT NULL,      -- amount owed (delivered goods minus payments)
    ytd_payment   NUMERIC(12, 2) NOT NULL,
    payment_cnt   INT NOT NULL,
    delivery_cnt  INT NOT NULL,
    data          VARCHAR(500) NOT NULL,        -- account notes (payment log of 'BC' pharmacies)
    PRIMARY KEY (centre_id, region_id, pharmacy_id),
    FOREIGN KEY (centre_id, region_id) REFERENCES regions (centre_id, region_id)
);
CREATE INDEX pharmacies_name_idx ON pharmacies (centre_id, region_id, last_name, first_name);

-- One row per payment received.
CREATE TABLE payments (
    payment_id          SERIAL PRIMARY KEY,
    pharmacy_id         INT NOT NULL,
    pharmacy_region_id  INT NOT NULL,
    pharmacy_centre_id  INT NOT NULL,
    region_id           INT NOT NULL,           -- region where the payment was received
    centre_id           INT NOT NULL,           -- centre where the payment was received
    amount              NUMERIC(6, 2) NOT NULL,
    info                VARCHAR(24) NOT NULL,
    FOREIGN KEY (pharmacy_centre_id, pharmacy_region_id, pharmacy_id)
        REFERENCES pharmacies (centre_id, region_id, pharmacy_id),
    FOREIGN KEY (centre_id, region_id) REFERENCES regions (centre_id, region_id)
);
CREATE INDEX payments_pharmacy_idx ON payments (pharmacy_centre_id, pharmacy_region_id, pharmacy_id);

CREATE TABLE products (
    product_id  INT PRIMARY KEY,                -- catalogue number
    image_id    INT NOT NULL,
    name        VARCHAR(24) NOT NULL,
    price       NUMERIC(5, 2) NOT NULL,
    data        VARCHAR(50) NOT NULL
);

-- Stock of every product at every centre.
CREATE TABLE stock (
    centre_id   INT NOT NULL REFERENCES centres (centre_id),
    product_id  INT NOT NULL REFERENCES products (product_id),
    quantity    INT NOT NULL,
    lot_01      VARCHAR(24) NOT NULL,           -- lot code the centre ships to region 1
    lot_02      VARCHAR(24) NOT NULL,
    lot_03      VARCHAR(24) NOT NULL,
    lot_04      VARCHAR(24) NOT NULL,
    lot_05      VARCHAR(24) NOT NULL,
    lot_06      VARCHAR(24) NOT NULL,
    lot_07      VARCHAR(24) NOT NULL,
    lot_08      VARCHAR(24) NOT NULL,
    lot_09      VARCHAR(24) NOT NULL,
    lot_10      VARCHAR(24) NOT NULL,           -- lot code the centre ships to region 10
    ytd         INT NOT NULL,                   -- units ordered from this stock
    order_cnt   INT NOT NULL,                   -- order lines supplied from this stock
    remote_cnt  INT NOT NULL,                   -- order lines supplied to orders of another centre
    data        VARCHAR(50) NOT NULL,
    PRIMARY KEY (centre_id, product_id)
);

CREATE TABLE orders (
    centre_id     INT NOT NULL,
    region_id     INT NOT NULL,
    order_no      INT NOT NULL,                 -- numbered per region
    pharmacy_id   INT NOT NULL,                 -- pharmacy of the same centre and region
    entry_day     INT NOT NULL,                 -- business day the order was entered
    carrier_id    INT,                          -- NULL until the order is delivered
    line_count    INT NOT NULL,
    all_local     INT NOT NULL,                 -- 1 if every line is supplied by the order's centre, else 0
    total_amount  NUMERIC(12, 2) NOT NULL,      -- amount after discount and taxes
    PRIMARY KEY (centre_id, region_id, order_no),
    FOREIGN KEY (centre_id, region_id, pharmacy_id) REFERENCES pharmacies (centre_id, region_id, pharmacy_id)
);
CREATE INDEX orders_pharmacy_idx ON orders (centre_id, region_id, pharmacy_id, order_no);

-- Orders entered but not yet delivered.
CREATE TABLE pending_orders (
    centre_id  INT NOT NULL,
    region_id  INT NOT NULL,
    order_no   INT NOT NULL,
    PRIMARY KEY (centre_id, region_id, order_no),
    FOREIGN KEY (centre_id, region_id, order_no) REFERENCES orders (centre_id, region_id, order_no)
);

CREATE TABLE order_lines (
    centre_id         INT NOT NULL,
    region_id         INT NOT NULL,
    order_no          INT NOT NULL,
    line_no           INT NOT NULL,
    product_id        INT NOT NULL,
    supply_centre_id  INT NOT NULL,             -- centre whose stock supplies the line
    delivery_day      INT,                      -- NULL until the order is delivered
    quantity          INT NOT NULL,
    amount            NUMERIC(6, 2) NOT NULL,   -- quantity * price
    lot_code          VARCHAR(24) NOT NULL,
    brand_generic     CHAR(1) NOT NULL CHECK (brand_generic IN ('B', 'G')),
    PRIMARY KEY (centre_id, region_id, order_no, line_no),
    FOREIGN KEY (centre_id, region_id, order_no) REFERENCES orders (centre_id, region_id, order_no),
    FOREIGN KEY (supply_centre_id, product_id) REFERENCES stock (centre_id, product_id)
);
CREATE INDEX order_lines_stock_idx ON order_lines (supply_centre_id, product_id);
