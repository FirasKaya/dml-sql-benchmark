-- Scenario 18: Order Fulfillment (status workflow with stock reservations)
-- Schema Definition (this file is shown to the model; source and design: build_family.py)

DROP TABLE IF EXISTS status_history CASCADE;
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS inventory CASCADE;

CREATE TABLE inventory (
    sku       VARCHAR(10) PRIMARY KEY,
    on_hand   INT NOT NULL,          -- units in the warehouse
    reserved  INT NOT NULL           -- units promised to paid or packed orders
);

CREATE TABLE orders (
    order_no     VARCHAR(10) PRIMARY KEY,
    customer     VARCHAR(30) NOT NULL,
    status       VARCHAR(10) NOT NULL CHECK (status IN ('PENDING', 'PAID', 'PACKED', 'SHIPPED', 'CANCELLED')),
    paid_seq     INT,                -- order of payment (1 = paid first); NULL while unpaid
    tracking_no  VARCHAR(20)
);

CREATE TABLE order_items (
    order_no  VARCHAR(10) NOT NULL REFERENCES orders (order_no),
    sku       VARCHAR(10) NOT NULL REFERENCES inventory (sku),
    qty       INT NOT NULL,
    PRIMARY KEY (order_no, sku)
);

CREATE TABLE status_history (
    history_id  SERIAL PRIMARY KEY,
    order_no    VARCHAR(10) NOT NULL REFERENCES orders (order_no),
    old_status  VARCHAR(10) NOT NULL,
    new_status  VARCHAR(10) NOT NULL
);
