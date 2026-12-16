-- Scenario 14: Web Shop with Gift Cards, Coupons and Loyalty Points
-- Invariant (Application Domain Rule) Validation Functions. The rules are kept in the application (as in the shops
-- studied by Warszawski and Bailis, SIGMOD 2017), not as table constraints.

CREATE OR REPLACE FUNCTION check_shop_rules()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    IF EXISTS (SELECT 1 FROM products WHERE stock < 0) THEN
        v_violations := array_append(v_violations, 'SHOP_STOCK_NEGATIVE: a product was sold beyond its stock.');
    END IF;
    IF EXISTS (SELECT 1 FROM gift_cards WHERE balance < 0) THEN
        v_violations := array_append(v_violations, 'SHOP_CARD_NEGATIVE: a gift card was overspent.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM gift_cards g
        WHERE g.balance <> (SELECT COALESCE(sum(t.amount), 0) FROM card_transactions t WHERE t.card_code = g.card_code)
    ) THEN
        v_violations := array_append(v_violations, 'SHOP_CARD_LEDGER: a gift card balance differs from its transactions.');
    END IF;
    IF EXISTS (SELECT 1 FROM coupons WHERE used_count > max_uses) THEN
        v_violations := array_append(v_violations, 'SHOP_COUPON_OVERUSED: a coupon was used more often than allowed.');
    END IF;
    IF EXISTS (SELECT 1 FROM loyalty WHERE points < 0) THEN
        v_violations := array_append(v_violations, 'SHOP_POINTS_NEGATIVE: a customer spent more loyalty points than owned.');
    END IF;
    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;
