-- Scenario 13: Retail Banking
-- Invariant (Application Domain Rule) Validation Functions. The total-balance rule spans two rows
-- (Berenson et al. 1995, A5B: x + y >= 0), so no table constraint can enforce it.

CREATE OR REPLACE FUNCTION check_banking_rules()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    IF EXISTS (SELECT 1 FROM accounts GROUP BY customer_id HAVING sum(balance) < 0) THEN
        v_violations := array_append(v_violations, 'BANK_TOTAL_NEGATIVE: a customer''s checking plus savings is negative.');
    END IF;

    IF EXISTS (SELECT 1 FROM accounts WHERE kind = 'SAVINGS' AND balance < 0) THEN
        v_violations := array_append(v_violations, 'BANK_SAVINGS_NEGATIVE: a savings balance is negative.');
    END IF;

    IF EXISTS (
        SELECT 1 FROM accounts a
        WHERE a.balance <> (SELECT COALESCE(sum(l.amount), 0) FROM ledger l WHERE l.account_no = a.account_no)
    ) THEN
        v_violations := array_append(v_violations, 'BANK_LEDGER_MISMATCH: an account balance differs from the sum of its ledger entries.');
    END IF;

    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;
