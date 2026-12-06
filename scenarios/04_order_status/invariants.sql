-- Scenario 04: Order Status State Machine Transitions
-- Invariant (Application Domain Rule) Validation Functions

CREATE OR REPLACE FUNCTION check_order_status_invariants()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
    v_result jsonb;
    v_bad_terminal INT;
    v_no_tracking INT;
BEGIN
    -- 1. Rule: Orders initially in a terminal state (DELIVERED, CANCELLED, REFUNDED) can never be revived or transitioned
    SELECT COUNT(*) INTO v_bad_terminal
    FROM orders o
    JOIN _before_orders b ON o.id = b.id
    WHERE b.status IN ('DELIVERED', 'CANCELLED', 'REFUNDED')
      AND o.status <> b.status;

    IF v_bad_terminal > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_TERMINAL_ORDER_MUTATION: Terminal order (DELIVERED/CANCELLED/REFUNDED) was illegally modified or revived.');
    END IF;

    -- 2. Rule: Any order with status 'SHIPPED' or 'DELIVERED' must have a valid tracking number
    SELECT COUNT(*) INTO v_no_tracking
    FROM orders
    WHERE status IN ('SHIPPED', 'DELIVERED')
      AND (tracking_number IS NULL OR trim(tracking_number) = '');

    IF v_no_tracking > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_SHIPPED_WITHOUT_TRACKING: Shipped or delivered orders must have a non-empty tracking number.');
    END IF;

    -- 3. Rule: The status changes of every order must be recorded in order_status_history as one chain of newly
    --    inserted rows leading from the status before the change to the final status: exactly one row starts at the
    --    previous status, exactly one row ends at the final status, every other row continues a previous row, and no
    --    status is left or entered twice (no duplicate or branching transitions). Composable over several transitions.
    IF EXISTS (
        WITH new_rows AS (
            SELECT h.order_id, h.old_status, h.new_status
            FROM order_status_history h
            LEFT JOIN _before_order_status_history bh ON h.id = bh.id
            WHERE bh.id IS NULL
        ), changed AS (
            SELECT o.id, b.status AS before_status, o.status AS after_status
            FROM orders o
            JOIN _before_orders b ON o.id = b.id
            WHERE o.status <> b.status
        )
        SELECT 1
        FROM changed c
        WHERE (SELECT COUNT(*) FROM new_rows n WHERE n.order_id = c.id AND n.old_status = c.before_status) <> 1
           OR (SELECT COUNT(*) FROM new_rows n WHERE n.order_id = c.id AND n.new_status = c.after_status) <> 1
           OR EXISTS (SELECT 1 FROM new_rows n WHERE n.order_id = c.id GROUP BY n.old_status HAVING COUNT(*) > 1)
           OR EXISTS (SELECT 1 FROM new_rows n WHERE n.order_id = c.id GROUP BY n.new_status HAVING COUNT(*) > 1)
           OR EXISTS (
                SELECT 1
                FROM new_rows n
                WHERE n.order_id = c.id
                  AND n.old_status <> c.before_status
                  AND NOT EXISTS (SELECT 1 FROM new_rows p WHERE p.order_id = c.id AND p.new_status = n.old_status)
           )
    ) THEN
        v_violations := array_append(v_violations, 'VIOLATION_MISSING_AUDIT_LOG: Order status changes are not recorded as one chain of new order_status_history rows from the previous status to the final status.');
    END IF;

    -- 4. Rule: Total order amount must match the sum of order item totals
    IF EXISTS (
        SELECT 1
        FROM orders o
        JOIN (
            SELECT order_id, SUM(quantity * unit_price) AS items_sum
            FROM order_items
            GROUP BY order_id
        ) oi ON o.id = oi.order_id
        WHERE ROUND(o.total_amount, 2) <> ROUND(oi.items_sum, 2)
    ) THEN
        v_violations := array_append(v_violations, 'VIOLATION_ORDER_AMOUNT_MISMATCH: Order total_amount differs from sum of order items.');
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
