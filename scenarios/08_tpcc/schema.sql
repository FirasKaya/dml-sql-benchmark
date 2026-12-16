-- Scenario 08: Wholesale Supplier Order Processing
-- Schema Definition (source and simplifications: README.md in this folder; this file is shown to the model)

DROP TABLE IF EXISTS order_line CASCADE;
DROP TABLE IF EXISTS new_order CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS history CASCADE;
DROP TABLE IF EXISTS customer CASCADE;
DROP TABLE IF EXISTS district CASCADE;
DROP TABLE IF EXISTS stock CASCADE;
DROP TABLE IF EXISTS item CASCADE;
DROP TABLE IF EXISTS warehouse CASCADE;

CREATE TABLE warehouse (
    w_id    INT PRIMARY KEY,
    w_name  VARCHAR(10) NOT NULL,
    w_tax   NUMERIC(4, 4) NOT NULL,        -- sales tax rate of the warehouse
    w_ytd   NUMERIC(12, 2) NOT NULL        -- year-to-date payment balance
);

CREATE TABLE district (
    d_id        INT NOT NULL,
    d_w_id      INT NOT NULL REFERENCES warehouse (w_id),
    d_name      VARCHAR(10) NOT NULL,
    d_tax       NUMERIC(4, 4) NOT NULL,    -- sales tax rate of the district
    d_ytd       NUMERIC(12, 2) NOT NULL,   -- year-to-date payment balance
    d_next_o_id INT NOT NULL,              -- next available order number in this district
    PRIMARY KEY (d_w_id, d_id)
);

CREATE TABLE customer (
    c_id           INT NOT NULL,
    c_d_id         INT NOT NULL,
    c_w_id         INT NOT NULL,
    c_first        VARCHAR(16) NOT NULL,
    c_middle       CHAR(2) NOT NULL,
    c_last         VARCHAR(16) NOT NULL,
    c_credit       CHAR(2) NOT NULL,       -- 'GC' good credit, 'BC' bad credit
    c_credit_lim   NUMERIC(12, 2) NOT NULL,
    c_discount     NUMERIC(4, 4) NOT NULL,
    c_balance      NUMERIC(12, 2) NOT NULL,
    c_ytd_payment  NUMERIC(12, 2) NOT NULL,
    c_payment_cnt  INT NOT NULL,
    c_delivery_cnt INT NOT NULL,
    PRIMARY KEY (c_w_id, c_d_id, c_id),
    FOREIGN KEY (c_w_id, c_d_id) REFERENCES district (d_w_id, d_id)
);

CREATE TABLE history (
    h_id     SERIAL PRIMARY KEY,           -- surrogate key (not in the specification)
    h_c_id   INT NOT NULL,
    h_c_d_id INT NOT NULL,
    h_c_w_id INT NOT NULL,
    h_d_id   INT NOT NULL,
    h_w_id   INT NOT NULL,
    h_date   TIMESTAMP NOT NULL,
    h_amount NUMERIC(6, 2) NOT NULL,
    h_data   VARCHAR(24) NOT NULL,
    FOREIGN KEY (h_c_w_id, h_c_d_id, h_c_id) REFERENCES customer (c_w_id, c_d_id, c_id),
    FOREIGN KEY (h_w_id, h_d_id) REFERENCES district (d_w_id, d_id)
);

CREATE TABLE orders (
    o_id         INT NOT NULL,
    o_d_id       INT NOT NULL,
    o_w_id       INT NOT NULL,
    o_c_id       INT NOT NULL,
    o_entry_d    TIMESTAMP NOT NULL,
    o_carrier_id INT,                      -- NULL until the order is delivered
    o_ol_cnt     INT NOT NULL,             -- number of order lines
    o_all_local  INT NOT NULL,             -- 1 if every line is supplied by the home warehouse, else 0
    PRIMARY KEY (o_w_id, o_d_id, o_id),
    FOREIGN KEY (o_w_id, o_d_id, o_c_id) REFERENCES customer (c_w_id, c_d_id, c_id)
);

CREATE TABLE new_order (
    no_o_id INT NOT NULL,
    no_d_id INT NOT NULL,
    no_w_id INT NOT NULL,
    PRIMARY KEY (no_w_id, no_d_id, no_o_id),
    FOREIGN KEY (no_w_id, no_d_id, no_o_id) REFERENCES orders (o_w_id, o_d_id, o_id)
);

CREATE TABLE item (
    i_id    INT PRIMARY KEY,
    i_name  VARCHAR(24) NOT NULL,
    i_price NUMERIC(5, 2) NOT NULL
);

CREATE TABLE stock (
    s_i_id       INT NOT NULL REFERENCES item (i_id),
    s_w_id       INT NOT NULL REFERENCES warehouse (w_id),
    s_quantity   INT NOT NULL,
    s_ytd        INT NOT NULL,
    s_order_cnt  INT NOT NULL,
    s_remote_cnt INT NOT NULL,
    PRIMARY KEY (s_w_id, s_i_id)
);

CREATE TABLE order_line (
    ol_o_id        INT NOT NULL,
    ol_d_id        INT NOT NULL,
    ol_w_id        INT NOT NULL,
    ol_number      INT NOT NULL,
    ol_i_id        INT NOT NULL,
    ol_supply_w_id INT NOT NULL,
    ol_delivery_d  TIMESTAMP,              -- NULL until the order is delivered
    ol_quantity    INT NOT NULL,
    ol_amount      NUMERIC(6, 2) NOT NULL,
    PRIMARY KEY (ol_w_id, ol_d_id, ol_o_id, ol_number),
    FOREIGN KEY (ol_w_id, ol_d_id, ol_o_id) REFERENCES orders (o_w_id, o_d_id, o_id),
    FOREIGN KEY (ol_supply_w_id, ol_i_id) REFERENCES stock (s_w_id, s_i_id)
);

CREATE INDEX idx_customer_name ON customer (c_w_id, c_d_id, c_last, c_first);
CREATE INDEX idx_orders_customer ON orders (o_w_id, o_d_id, o_c_id, o_id);
