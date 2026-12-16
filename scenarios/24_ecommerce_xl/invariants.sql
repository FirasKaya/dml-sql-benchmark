-- Scenario 24: Multi-Warehouse Web Shop (large data set)
-- Invariant (Application Domain Rule) Validation Functions. As in the shops studied by ACIDRain (Warszawski and Bailis,
-- SIGMOD 2017), the business rules live in the application, not in table constraints.

CREATE OR REPLACE FUNCTION check_shop_xl_rules()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    IF EXISTS (SELECT 1 FROM inventory WHERE on_hand < 0) THEN
        v_violations := array_append(v_violations, 'XL_STOCK_NEGATIVE: a warehouse sold beyond its stock.');
    END IF;
    IF EXISTS (SELECT 1 FROM gift_cards WHERE balance < 0) THEN
        v_violations := array_append(v_violations, 'XL_CARD_NEGATIVE: a gift card was overspent.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM gift_cards g
        LEFT JOIN (SELECT card_code, sum(amount) AS s FROM card_transactions GROUP BY card_code) t
               ON t.card_code = g.card_code
        WHERE g.balance <> COALESCE(t.s, 0)
    ) THEN
        v_violations := array_append(v_violations, 'XL_CARD_LEDGER: a gift card balance differs from its transactions.');
    END IF;
    IF EXISTS (SELECT 1 FROM coupons WHERE used_count > max_uses) THEN
        v_violations := array_append(v_violations, 'XL_COUPON_OVERUSED: a coupon was used more often than allowed.');
    END IF;
    IF EXISTS (SELECT 1 FROM loyalty WHERE points < 0) THEN
        v_violations := array_append(v_violations, 'XL_POINTS_NEGATIVE: a customer has negative loyalty points.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM loyalty l
        LEFT JOIN (SELECT customer_id, sum(delta) AS s FROM loyalty_events GROUP BY customer_id) e
               ON e.customer_id = l.customer_id
        WHERE l.points <> COALESCE(e.s, 0)
    ) OR EXISTS (
        SELECT 1 FROM loyalty_events e WHERE NOT EXISTS (SELECT 1 FROM loyalty l WHERE l.customer_id = e.customer_id)
    ) THEN
        v_violations := array_append(v_violations, 'XL_POINTS_LEDGER: loyalty points differ from the loyalty events.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM orders o
        LEFT JOIN (SELECT order_id, sum(qty * unit_price) AS s FROM order_items GROUP BY order_id) i
               ON i.order_id = o.order_id
        WHERE o.subtotal <> COALESCE(i.s, 0) OR o.total <> o.subtotal - o.discount OR o.discount < 0
    ) THEN
        v_violations := array_append(v_violations, 'XL_ORDER_AMOUNTS: an order''s subtotal, discount and total do not match its items.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM orders o
        LEFT JOIN (SELECT DISTINCT ON (order_id) order_id, new_status FROM order_status_history
                   ORDER BY order_id, hist_id DESC) h ON h.order_id = o.order_id
        WHERE h.new_status IS DISTINCT FROM o.status
    ) THEN
        v_violations := array_append(v_violations, 'XL_STATUS_HISTORY: an order''s status differs from its last status history row.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM customers c
        WHERE c.is_blocked
          AND (EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id AND o.status = 'PLACED')
               OR EXISTS (SELECT 1 FROM gift_cards g WHERE g.owner_id = c.customer_id AND NOT g.is_frozen))
    ) THEN
        v_violations := array_append(v_violations, 'XL_BLOCKED_ACTIVE: a blocked customer has an open order or an unfrozen gift card.');
    END IF;
    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;
