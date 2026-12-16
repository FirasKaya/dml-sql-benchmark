-- Scenario 18: Order Fulfillment
-- Invariant (Application Domain Rule) Validation Functions

CREATE OR REPLACE FUNCTION check_fulfillment_rules()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    IF EXISTS (
        SELECT 1 FROM inventory i
        WHERE i.reserved <> (SELECT COALESCE(sum(oi.qty), 0) FROM order_items oi JOIN orders o ON o.order_no = oi.order_no
                             WHERE oi.sku = i.sku AND o.status IN ('PAID', 'PACKED'))
    ) THEN
        v_violations := array_append(v_violations, 'FUL_RESERVED: reserved differs from the units of paid and packed orders.');
    END IF;
    IF EXISTS (SELECT 1 FROM inventory WHERE reserved > on_hand OR on_hand < 0) THEN
        v_violations := array_append(v_violations, 'FUL_OVERRESERVED: more units reserved than on hand.');
    END IF;
    IF EXISTS (SELECT 1 FROM orders WHERE (status = 'SHIPPED') <> (tracking_no IS NOT NULL)) THEN
        v_violations := array_append(v_violations, 'FUL_TRACKING: a tracking number exists exactly for shipped orders.');
    END IF;
    IF EXISTS (SELECT 1 FROM orders WHERE paid_seq IS NOT NULL GROUP BY paid_seq HAVING count(*) > 1) THEN
        v_violations := array_append(v_violations, 'FUL_PAID_SEQ: two orders share a payment position.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM orders o
        WHERE EXISTS (SELECT 1 FROM status_history h WHERE h.order_no = o.order_no)
          AND o.status <> (SELECT h.new_status FROM status_history h WHERE h.order_no = o.order_no
                           ORDER BY h.history_id DESC LIMIT 1)
    ) THEN
        v_violations := array_append(v_violations, 'FUL_HISTORY: an order''s status differs from its latest history entry.');
    END IF;
    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;
