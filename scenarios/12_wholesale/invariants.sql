-- Scenario 12: Wholesale Order Processing
-- Invariant (Application Domain Rule) Validation Functions, adapted from the TPC-C Consistency Conditions
-- (Rev. 5.11, Clause 3.3.2: CC1, CC2, CC4, CC5/CC7, CC10) to this simplified schema.

CREATE OR REPLACE FUNCTION check_wholesale_consistency()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    -- (CC2) next_order_no - 1 is the district's highest order number
    IF EXISTS (
        SELECT 1 FROM districts d
        WHERE d.next_order_no - 1 <> (SELECT COALESCE(MAX(o.order_no), 0) FROM orders o WHERE o.district_id = d.district_id)
    ) THEN
        v_violations := array_append(v_violations, 'WS_ORDER_NUMBERS: next_order_no - 1 differs from the highest order number of the district.');
    END IF;

    -- (CC4) line_count equals the number of order lines
    IF EXISTS (
        SELECT 1 FROM orders o
        WHERE o.line_count <> (SELECT count(*) FROM order_lines l WHERE l.district_id = o.district_id AND l.order_no = o.order_no)
    ) THEN
        v_violations := array_append(v_violations, 'WS_LINE_COUNT: line_count differs from the number of order lines.');
    END IF;

    -- (CC5/CC7) an order has a carrier exactly when all its lines are delivered
    IF EXISTS (
        SELECT 1 FROM orders o JOIN order_lines l ON l.district_id = o.district_id AND l.order_no = o.order_no
        WHERE (o.carrier_id IS NULL) = l.delivered
    ) THEN
        v_violations := array_append(v_violations, 'WS_DELIVERY_STATE: an order''s carrier and its lines'' delivered flags disagree.');
    END IF;

    -- (CC1-style) the district's ytd equals the payments recorded for the district
    IF EXISTS (
        SELECT 1 FROM districts d
        WHERE d.ytd <> (SELECT COALESCE(SUM(p.amount), 0) FROM payments p WHERE p.district_id = d.district_id)
    ) THEN
        v_violations := array_append(v_violations, 'WS_DISTRICT_YTD: ytd differs from the payments recorded for the district.');
    END IF;

    -- (CC10) balance = delivered amounts - payments; ytd_payment and payment_cnt match the payments
    IF EXISTS (
        SELECT 1 FROM customers c
        WHERE c.balance <> (SELECT COALESCE(SUM(l.amount), 0) FROM orders o
                            JOIN order_lines l ON l.district_id = o.district_id AND l.order_no = o.order_no
                            WHERE o.customer_id = c.customer_id AND l.delivered)
                         - (SELECT COALESCE(SUM(p.amount), 0) FROM payments p WHERE p.customer_id = c.customer_id)
           OR c.ytd_payment <> (SELECT COALESCE(SUM(p.amount), 0) FROM payments p WHERE p.customer_id = c.customer_id)
           OR c.payment_cnt <> (SELECT count(*) FROM payments p WHERE p.customer_id = c.customer_id)
           OR c.delivery_cnt <> (SELECT count(*) FROM orders o WHERE o.customer_id = c.customer_id AND o.carrier_id IS NOT NULL)
    ) THEN
        v_violations := array_append(v_violations, 'WS_CUSTOMER_ACCOUNT: a customer''s balance or counters differ from the orders and payments.');
    END IF;

    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;
