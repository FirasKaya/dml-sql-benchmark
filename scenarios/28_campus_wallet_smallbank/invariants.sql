-- Scenario 28: Campus Card Wallets (SmallBank, large data set)
-- Invariant (Application Domain Rule) Validation Functions. As in SmallBank, the rules live in the application, not in
-- table constraints. SmallBank has few state invariants: a savings wallet is never negative, and every card holder keeps
-- exactly one savings and one spending wallet. There is no ledger (as in SmallBank), so a lost update leaves no trace in
-- the final state of its own: it is detected by the state-effect contract.

CREATE OR REPLACE FUNCTION check_campus_wallet_rules()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    IF EXISTS (SELECT 1 FROM savings_wallets WHERE balance < 0) THEN
        v_violations := array_append(v_violations, 'CW_SAVINGS_NEGATIVE: a savings wallet balance is negative.');
    END IF;
    IF EXISTS (SELECT 1 FROM card_holders h
               WHERE NOT EXISTS (SELECT 1 FROM savings_wallets s WHERE s.student_no = h.student_no)
                  OR NOT EXISTS (SELECT 1 FROM spending_wallets c WHERE c.student_no = h.student_no)) THEN
        v_violations := array_append(v_violations, 'CW_WALLET_MISSING: a card holder lacks a savings or a spending wallet.');
    END IF;
    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;
