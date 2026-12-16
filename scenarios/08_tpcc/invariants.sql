-- Scenario 08: TPC-C (scaled down)
-- Invariant (Application Domain Rule) Validation Functions
--
-- The rules are the Consistency Conditions of the TPC-C specification (Rev. 5.11, Clause 3.3.2),
-- not rules written for this thesis. Condition 11 is omitted: it holds only for the initially
-- populated database (it fixes the number of delivered orders per district). All conditions are
-- single-state conditions on the final database state.

CREATE OR REPLACE FUNCTION check_tpcc_consistency()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    -- CC1: W_YTD = sum(D_YTD) of the warehouse's districts
    IF EXISTS (
        SELECT 1 FROM warehouse w
        WHERE w.w_ytd <> (SELECT COALESCE(SUM(d.d_ytd), 0) FROM district d WHERE d.d_w_id = w.w_id)
    ) THEN
        v_violations := array_append(v_violations, 'CC1_WAREHOUSE_YTD: w_ytd differs from the sum of d_ytd of its districts.');
    END IF;

    -- CC2: D_NEXT_O_ID - 1 = max(O_ID) = max(NO_O_ID) for each district
    IF EXISTS (
        SELECT 1 FROM district d
        WHERE d.d_next_o_id - 1 <> (SELECT COALESCE(MAX(o.o_id), 0) FROM orders o
                                     WHERE o.o_w_id = d.d_w_id AND o.o_d_id = d.d_id)
           OR (EXISTS (SELECT 1 FROM new_order n WHERE n.no_w_id = d.d_w_id AND n.no_d_id = d.d_id)
               AND d.d_next_o_id - 1 <> (SELECT MAX(n.no_o_id) FROM new_order n
                                          WHERE n.no_w_id = d.d_w_id AND n.no_d_id = d.d_id))
    ) THEN
        v_violations := array_append(v_violations, 'CC2_ORDER_NUMBERS: d_next_o_id - 1 differs from the highest order number of the district.');
    END IF;

    -- CC3: max(NO_O_ID) - min(NO_O_ID) + 1 = number of NEW-ORDER rows, per district (no gaps)
    IF EXISTS (
        SELECT 1 FROM new_order n
        GROUP BY n.no_w_id, n.no_d_id
        HAVING MAX(n.no_o_id) - MIN(n.no_o_id) + 1 <> COUNT(*)
    ) THEN
        v_violations := array_append(v_violations, 'CC3_NEW_ORDER_GAPS: undelivered orders of a district are not a contiguous range.');
    END IF;

    -- CC4: sum(O_OL_CNT) = number of ORDER-LINE rows, per district
    IF EXISTS (
        SELECT 1 FROM district d
        WHERE (SELECT COALESCE(SUM(o.o_ol_cnt), 0) FROM orders o WHERE o.o_w_id = d.d_w_id AND o.o_d_id = d.d_id)
           <> (SELECT COUNT(*) FROM order_line l WHERE l.ol_w_id = d.d_w_id AND l.ol_d_id = d.d_id)
    ) THEN
        v_violations := array_append(v_violations, 'CC4_LINE_COUNT_DISTRICT: sum of o_ol_cnt differs from the number of order lines in a district.');
    END IF;

    -- CC5: O_CARRIER_ID is NULL exactly when the order has a NEW-ORDER row
    IF EXISTS (
        SELECT 1 FROM orders o
        WHERE (o.o_carrier_id IS NULL) <> EXISTS (SELECT 1 FROM new_order n
                                                    WHERE n.no_w_id = o.o_w_id AND n.no_d_id = o.o_d_id
                                                      AND n.no_o_id = o.o_id)
    ) OR EXISTS (
        SELECT 1 FROM new_order n
        WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.o_w_id = n.no_w_id AND o.o_d_id = n.no_d_id
                                                    AND o.o_id = n.no_o_id)
    ) THEN
        v_violations := array_append(v_violations, 'CC5_CARRIER_VS_NEW_ORDER: an order is undelivered (no carrier) but not pending, or pending but has a carrier.');
    END IF;

    -- CC6: O_OL_CNT = number of ORDER-LINE rows of the order
    IF EXISTS (
        SELECT 1 FROM orders o
        WHERE o.o_ol_cnt <> (SELECT COUNT(*) FROM order_line l
                              WHERE l.ol_w_id = o.o_w_id AND l.ol_d_id = o.o_d_id AND l.ol_o_id = o.o_id)
    ) THEN
        v_violations := array_append(v_violations, 'CC6_LINE_COUNT_ORDER: o_ol_cnt differs from the number of lines of an order.');
    END IF;

    -- CC7: OL_DELIVERY_D is NULL exactly when the order's O_CARRIER_ID is NULL
    IF EXISTS (
        SELECT 1 FROM order_line l
        JOIN orders o ON o.o_w_id = l.ol_w_id AND o.o_d_id = l.ol_d_id AND o.o_id = l.ol_o_id
        WHERE (l.ol_delivery_d IS NULL) <> (o.o_carrier_id IS NULL)
    ) THEN
        v_violations := array_append(v_violations, 'CC7_DELIVERY_DATE: an order line delivery date does not match its order''s carrier.');
    END IF;

    -- CC8: W_YTD = sum(H_AMOUNT) of payments made at the warehouse
    IF EXISTS (
        SELECT 1 FROM warehouse w
        WHERE w.w_ytd <> (SELECT COALESCE(SUM(h.h_amount), 0) FROM history h WHERE h.h_w_id = w.w_id)
    ) THEN
        v_violations := array_append(v_violations, 'CC8_WAREHOUSE_HISTORY: w_ytd differs from the payments recorded in history.');
    END IF;

    -- CC9: D_YTD = sum(H_AMOUNT) of payments made at the district
    IF EXISTS (
        SELECT 1 FROM district d
        WHERE d.d_ytd <> (SELECT COALESCE(SUM(h.h_amount), 0) FROM history h
                           WHERE h.h_w_id = d.d_w_id AND h.h_d_id = d.d_id)
    ) THEN
        v_violations := array_append(v_violations, 'CC9_DISTRICT_HISTORY: d_ytd differs from the payments recorded in history.');
    END IF;

    -- CC10: C_BALANCE = sum(OL_AMOUNT of delivered lines) - sum(H_AMOUNT) for each customer
    IF EXISTS (
        SELECT 1 FROM customer c
        WHERE c.c_balance <>
              (SELECT COALESCE(SUM(l.ol_amount), 0)
                 FROM order_line l
                 JOIN orders o ON o.o_w_id = l.ol_w_id AND o.o_d_id = l.ol_d_id AND o.o_id = l.ol_o_id
                WHERE o.o_w_id = c.c_w_id AND o.o_d_id = c.c_d_id AND o.o_c_id = c.c_id
                  AND l.ol_delivery_d IS NOT NULL)
            - (SELECT COALESCE(SUM(h.h_amount), 0) FROM history h
                WHERE h.h_c_w_id = c.c_w_id AND h.h_c_d_id = c.c_d_id AND h.h_c_id = c.c_id)
    ) THEN
        v_violations := array_append(v_violations, 'CC10_CUSTOMER_BALANCE: c_balance differs from delivered order amounts minus payments.');
    END IF;

    -- CC12: C_BALANCE + C_YTD_PAYMENT = sum(OL_AMOUNT of delivered lines) for each customer
    IF EXISTS (
        SELECT 1 FROM customer c
        WHERE c.c_balance + c.c_ytd_payment <>
              (SELECT COALESCE(SUM(l.ol_amount), 0)
                 FROM order_line l
                 JOIN orders o ON o.o_w_id = l.ol_w_id AND o.o_d_id = l.ol_d_id AND o.o_id = l.ol_o_id
                WHERE o.o_w_id = c.c_w_id AND o.o_d_id = c.c_d_id AND o.o_c_id = c.c_id
                  AND l.ol_delivery_d IS NOT NULL)
    ) THEN
        v_violations := array_append(v_violations, 'CC12_CUSTOMER_YTD: c_balance + c_ytd_payment differs from delivered order amounts.');
    END IF;

    IF array_length(v_violations, 1) IS NULL THEN
        RETURN jsonb_build_object('passed', TRUE, 'violations', '[]'::jsonb);
    END IF;
    RETURN jsonb_build_object('passed', FALSE, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;
