-- Scenario 27: Medical-Supply Distribution Network
-- Invariant (Application Domain Rule) Validation Function.
--
-- CC1-CC12 are the Consistency Conditions of the TPC-C specification (Rev. 5.11, Clause 3.3.2), with the TPC-C
-- tables renamed (WAREHOUSE = centres, DISTRICT = regions, CUSTOMER = pharmacies, HISTORY = payments,
-- NEW-ORDER = pending_orders, ORDER-LINE = order_lines, O_ENTRY_D / OL_DELIVERY_D = entry_day / delivery_day).
-- CC11 fixes the number of delivered orders of the initial population (2,100 per district) in TPC-C; here it is
-- generalised to "every order below the oldest pending order of a region is delivered", which holds for the
-- initial population (where it gives TPC-C's constant) and is preserved by New-Order and Delivery.
-- X1-X3 are additional ledger conditions of this family (the counters equal what the tables record); they hold by
-- construction because the generated history was produced by the same transactions.
-- All conditions are single-state conditions on the final database state. They are written as count(*) > 0 rather
-- than EXISTS: EXISTS is planned for the first row (nested loops), which over 60,000 order lines without statistics
-- (right after a reset) takes seconds when no row violates the condition.

CREATE OR REPLACE FUNCTION check_distribution_consistency()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
    v_cc10 boolean;
    v_cc12 boolean;
    v_x2 boolean;
BEGIN
    -- CC1: centre ytd = sum of the ytd of its regions
    IF (SELECT count(*) FROM (
        SELECT 1 FROM centres c
        LEFT JOIN (SELECT centre_id, sum(ytd) AS s FROM regions GROUP BY centre_id) r ON r.centre_id = c.centre_id
        WHERE c.ytd <> COALESCE(r.s, 0)
    ) z) > 0 THEN
        v_violations := array_append(v_violations, 'CC1_CENTRE_YTD: a centre''s ytd differs from the sum of its regions'' ytd.');
    END IF;

    -- CC2: next_order_no - 1 = max(order_no) of the region = max(order_no) of its pending orders
    IF (SELECT count(*) FROM (
        SELECT 1 FROM regions r
        LEFT JOIN (SELECT centre_id, region_id, max(order_no) AS m FROM orders GROUP BY centre_id, region_id) o
               ON o.centre_id = r.centre_id AND o.region_id = r.region_id
        LEFT JOIN (SELECT centre_id, region_id, max(order_no) AS m FROM pending_orders GROUP BY centre_id, region_id) n
               ON n.centre_id = r.centre_id AND n.region_id = r.region_id
        WHERE r.next_order_no - 1 <> COALESCE(o.m, 0)
           OR (n.m IS NOT NULL AND r.next_order_no - 1 <> n.m)
    ) z) > 0 THEN
        v_violations := array_append(v_violations, 'CC2_ORDER_NUMBERS: next_order_no - 1 differs from the highest order number of a region.');
    END IF;

    -- CC3: the pending orders of a region form a contiguous range
    IF (SELECT count(*) FROM (
        SELECT 1 FROM pending_orders GROUP BY centre_id, region_id
        HAVING max(order_no) - min(order_no) + 1 <> count(*)
    ) z) > 0 THEN
        v_violations := array_append(v_violations, 'CC3_PENDING_GAPS: the pending orders of a region are not a contiguous range.');
    END IF;

    -- CC4: sum(line_count) of a region's orders = number of order lines of the region
    IF (SELECT count(*) FROM (
        SELECT 1 FROM (SELECT centre_id, region_id, sum(line_count) AS s FROM orders GROUP BY centre_id, region_id) o
        FULL JOIN (SELECT centre_id, region_id, count(*) AS n FROM order_lines GROUP BY centre_id, region_id) l
               ON l.centre_id = o.centre_id AND l.region_id = o.region_id
        WHERE COALESCE(o.s, 0) <> COALESCE(l.n, 0)
    ) z) > 0 THEN
        v_violations := array_append(v_violations, 'CC4_LINE_COUNT_REGION: sum of line_count differs from the number of order lines of a region.');
    END IF;

    -- CC5: carrier_id is NULL exactly when the order is pending
    IF (SELECT count(*) FROM (
        SELECT 1 FROM orders o
        LEFT JOIN pending_orders n
               ON n.centre_id = o.centre_id AND n.region_id = o.region_id AND n.order_no = o.order_no
        WHERE (o.carrier_id IS NULL) <> (n.order_no IS NOT NULL)
    ) z) > 0 THEN
        v_violations := array_append(v_violations, 'CC5_CARRIER_VS_PENDING: an order has no carrier but is not pending, or is pending but has a carrier.');
    END IF;

    -- CC6: line_count = number of lines of the order
    IF (SELECT count(*) FROM (
        SELECT 1 FROM orders o
        LEFT JOIN (SELECT centre_id, region_id, order_no, count(*) AS n FROM order_lines
                   GROUP BY centre_id, region_id, order_no) l
               ON l.centre_id = o.centre_id AND l.region_id = o.region_id AND l.order_no = o.order_no
        WHERE o.line_count <> COALESCE(l.n, 0)
    ) z) > 0 THEN
        v_violations := array_append(v_violations, 'CC6_LINE_COUNT_ORDER: line_count differs from the number of lines of an order.');
    END IF;

    -- CC7: delivery_day of a line is NULL exactly when the order's carrier_id is NULL
    IF (SELECT count(*) FROM (
        SELECT 1 FROM order_lines l
        JOIN orders o ON o.centre_id = l.centre_id AND o.region_id = l.region_id AND o.order_no = l.order_no
        WHERE (l.delivery_day IS NULL) <> (o.carrier_id IS NULL)
    ) z) > 0 THEN
        v_violations := array_append(v_violations, 'CC7_DELIVERY_DAY: an order line''s delivery_day does not match its order''s carrier.');
    END IF;

    -- CC8: centre ytd = sum of the payments received at the centre
    IF (SELECT count(*) FROM (
        SELECT 1 FROM centres c
        LEFT JOIN (SELECT centre_id, sum(amount) AS s FROM payments GROUP BY centre_id) h ON h.centre_id = c.centre_id
        WHERE c.ytd <> COALESCE(h.s, 0)
    ) z) > 0 THEN
        v_violations := array_append(v_violations, 'CC8_CENTRE_PAYMENTS: a centre''s ytd differs from the payments received there.');
    END IF;

    -- CC9: region ytd = sum of the payments received in the region
    IF (SELECT count(*) FROM (
        SELECT 1 FROM regions r
        LEFT JOIN (SELECT centre_id, region_id, sum(amount) AS s FROM payments GROUP BY centre_id, region_id) h
               ON h.centre_id = r.centre_id AND h.region_id = r.region_id
        WHERE r.ytd <> COALESCE(h.s, 0)
    ) z) > 0 THEN
        v_violations := array_append(v_violations, 'CC9_REGION_PAYMENTS: a region''s ytd differs from the payments received there.');
    END IF;

    -- CC10 and CC12: balance = delivered line amounts - payments; balance + ytd_payment = delivered line amounts
    -- (X3: delivery_cnt = number of delivered orders; X2: payment_cnt = number of payments)
    SELECT COALESCE(bool_or(p.balance <> COALESCE(d.amount, 0) - COALESCE(h.amount, 0)), FALSE),
           COALESCE(bool_or(p.balance + p.ytd_payment <> COALESCE(d.amount, 0)), FALSE),
           COALESCE(bool_or(p.payment_cnt <> COALESCE(h.n, 0) OR p.delivery_cnt <> COALESCE(d.n, 0)), FALSE)
    INTO v_cc10, v_cc12, v_x2
    FROM pharmacies p
    LEFT JOIN (SELECT o.centre_id, o.region_id, o.pharmacy_id, sum(l.amount) AS amount,
                      count(DISTINCT o.order_no) AS n
               FROM orders o
               JOIN order_lines l ON l.centre_id = o.centre_id AND l.region_id = o.region_id AND l.order_no = o.order_no
               WHERE l.delivery_day IS NOT NULL
               GROUP BY o.centre_id, o.region_id, o.pharmacy_id) d
           ON d.centre_id = p.centre_id AND d.region_id = p.region_id AND d.pharmacy_id = p.pharmacy_id
    LEFT JOIN (SELECT pharmacy_centre_id, pharmacy_region_id, pharmacy_id, sum(amount) AS amount, count(*) AS n
               FROM payments GROUP BY pharmacy_centre_id, pharmacy_region_id, pharmacy_id) h
           ON h.pharmacy_centre_id = p.centre_id AND h.pharmacy_region_id = p.region_id AND h.pharmacy_id = p.pharmacy_id;
    IF v_cc10 THEN
        v_violations := array_append(v_violations, 'CC10_PHARMACY_BALANCE: a pharmacy''s balance differs from delivered order amounts minus payments.');
    END IF;

    -- CC11 (generalised): orders - pending orders of a region = orders numbered below the oldest pending order
    IF (SELECT count(*) FROM (
        SELECT 1 FROM regions r
        LEFT JOIN (SELECT centre_id, region_id, count(*) AS n FROM orders GROUP BY centre_id, region_id) o
               ON o.centre_id = r.centre_id AND o.region_id = r.region_id
        LEFT JOIN (SELECT centre_id, region_id, count(*) AS n, min(order_no) AS m FROM pending_orders
                   GROUP BY centre_id, region_id) n
               ON n.centre_id = r.centre_id AND n.region_id = r.region_id
        WHERE COALESCE(o.n, 0) - COALESCE(n.n, 0) <> COALESCE(n.m, r.next_order_no) - 1
    ) z) > 0 THEN
        v_violations := array_append(v_violations, 'CC11_DELIVERED_ORDERS: the delivered orders of a region are not exactly the orders below its oldest pending order.');
    END IF;

    IF v_cc12 THEN
        v_violations := array_append(v_violations, 'CC12_PHARMACY_YTD: balance + ytd_payment differs from delivered order amounts.');
    END IF;

    -- X1: stock counters = what the order lines record
    IF (SELECT count(*) FROM (
        SELECT 1 FROM stock s
        LEFT JOIN (SELECT l.supply_centre_id, l.product_id, sum(l.quantity) AS units, count(*) AS n,
                          count(*) FILTER (WHERE l.supply_centre_id <> l.centre_id) AS remote
                   FROM order_lines l GROUP BY l.supply_centre_id, l.product_id) x
               ON x.supply_centre_id = s.centre_id AND x.product_id = s.product_id
        WHERE s.ytd <> COALESCE(x.units, 0) OR s.order_cnt <> COALESCE(x.n, 0)
           OR s.remote_cnt <> COALESCE(x.remote, 0) OR s.quantity < 0
    ) z) > 0 THEN
        v_violations := array_append(v_violations, 'X1_STOCK_LEDGER: a stock row''s ytd, order_cnt or remote_cnt differs from its order lines (or its quantity is negative).');
    END IF;

    -- X2 and X3: payment and delivery counters of the pharmacies
    IF v_x2 THEN
        v_violations := array_append(v_violations, 'X2_PHARMACY_COUNTERS: a pharmacy''s payment_cnt or delivery_cnt differs from its payments or delivered orders.');
    END IF;

    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;
