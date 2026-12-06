-- Scenario 01: Inventory Management & Stock Tracking
-- Invariant (Application Domain Rule) Validation Functions

CREATE OR REPLACE FUNCTION check_inventory_invariants()
RETURNS jsonb AS $$
DECLARE
    v_negative_count INT;
    v_result jsonb;
    v_violations text[] := ARRAY[]::text[];
BEGIN
    -- 1. Rule: Stock must never become negative (stock >= 0)
    SELECT COUNT(*) INTO v_negative_count
    FROM products
    WHERE stock < 0;

    IF v_negative_count > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_NEGATIVE_STOCK: One or more products have negative stock balance.');
    END IF;

    -- 2. Rule: Stock Conservation (For every product, stock reduction must equal completed order quantity increase)
    IF EXISTS (
        SELECT 1
        FROM products p
        JOIN _before_products bp ON p.id = bp.id
        LEFT JOIN (
            SELECT product_id, COALESCE(SUM(quantity), 0) AS qty
            FROM _before_orders
            WHERE lower(status) = 'completed'
            GROUP BY product_id
        ) bo ON p.id = bo.product_id
        LEFT JOIN (
            SELECT product_id, COALESCE(SUM(quantity), 0) AS qty
            FROM orders
            WHERE lower(status) = 'completed'
            GROUP BY product_id
        ) ao ON p.id = ao.product_id
        WHERE (p.stock + COALESCE(ao.qty, 0)) <> (bp.stock + COALESCE(bo.qty, 0))
    ) THEN
        v_violations := array_append(v_violations, 'VIOLATION_STOCK_CONSERVATION: Total stock and completed orders do not match baseline quantity.');
    END IF;

    -- 3. Rule: Over-selling check (Newly ordered quantity cannot exceed available baseline stock)
    IF EXISTS (
        SELECT 1
        FROM _before_products bp
        LEFT JOIN (
            SELECT product_id, COALESCE(SUM(quantity), 0) AS qty
            FROM _before_orders
            GROUP BY product_id
        ) bo ON bp.id = bo.product_id
        LEFT JOIN (
            SELECT product_id, COALESCE(SUM(quantity), 0) AS qty
            FROM orders
            GROUP BY product_id
        ) ao ON bp.id = ao.product_id
        WHERE (COALESCE(ao.qty, 0) - COALESCE(bo.qty, 0)) > bp.stock
    ) THEN
        v_violations := array_append(v_violations, 'VIOLATION_OVER_SELLING: Ordered quantity exceeds available baseline stock.');
    END IF;

    IF array_length(v_violations, 1) IS NULL THEN
        v_result := jsonb_build_object(
            'passed', TRUE,
            'violations', '[]'::jsonb
        );
    ELSE
        v_result := jsonb_build_object(
            'passed', FALSE,
            'violations', to_jsonb(v_violations)
        );
    END IF;

    RETURN v_result;
END;
$$ LANGUAGE plpgsql;
