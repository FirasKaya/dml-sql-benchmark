-- Scenario 02: Bank Money Transfer
-- Invariant (Application Domain Rule) Validation Functions

CREATE OR REPLACE FUNCTION check_transfer_invariants()
RETURNS jsonb AS $$
DECLARE
    v_negative_count INT;
    v_total_balance NUMERIC(12, 2);
    v_expected_total NUMERIC(12, 2);
    v_result jsonb;
    v_violations text[] := ARRAY[]::text[];
BEGIN
    -- 1. Rule: No account balance can ever be negative (balance >= 0)
    SELECT COUNT(*) INTO v_negative_count
    FROM accounts
    WHERE balance < 0;

    IF v_negative_count > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_NEGATIVE_BALANCE: One or more accounts have negative balance.');
    END IF;

    -- 2. Rule: Total money conservation rule (Sum of balances after transaction must equal sum before transaction)
    SELECT COALESCE(SUM(balance), 0) INTO v_expected_total
    FROM _before_accounts;

    SELECT COALESCE(SUM(balance), 0) INTO v_total_balance
    FROM accounts;

    IF v_total_balance <> v_expected_total THEN
        v_violations := array_append(v_violations,
            format('VIOLATION_MONEY_CONSERVATION: Total system balance violated. Expected: %s, Actual: %s', v_expected_total, v_total_balance)
        );
    END IF;

    -- 3. Rule: Inactive account protection (No transfer may involve an account with is_active = FALSE)
    IF EXISTS (
        SELECT 1
        FROM transfers t
        JOIN accounts a_from ON t.from_account_id = a_from.id
        JOIN accounts a_to ON t.to_account_id = a_to.id
        LEFT JOIN _before_accounts b_from ON t.from_account_id = b_from.id
        LEFT JOIN _before_accounts b_to ON t.to_account_id = b_to.id
        WHERE NOT a_from.is_active
           OR NOT a_to.is_active
           OR NOT COALESCE(b_from.is_active, TRUE)
           OR NOT COALESCE(b_to.is_active, TRUE)
    ) THEN
        v_violations := array_append(v_violations, 'VIOLATION_INACTIVE_ACCOUNT_TRANSFER: Transfer involved an inactive or restricted account.');
    END IF;

    -- 4. Rule: Symmetric transfer check (Every account's balance change must equal the net amount of the
    --    newly recorded transfers: incoming minus outgoing). Composable over several transfers in one D0 -> D1.
    IF EXISTS (
        SELECT 1
        FROM accounts a
        JOIN _before_accounts b ON a.id = b.id
        LEFT JOIN (
            SELECT moves.account_id, SUM(moves.delta) AS net_amount
            FROM (
                SELECT t.to_account_id AS account_id, t.amount AS delta
                FROM transfers t
                LEFT JOIN _before_transfers bt ON t.id = bt.id
                WHERE bt.id IS NULL
                UNION ALL
                SELECT t.from_account_id AS account_id, -t.amount AS delta
                FROM transfers t
                LEFT JOIN _before_transfers bt ON t.id = bt.id
                WHERE bt.id IS NULL
            ) moves
            GROUP BY moves.account_id
        ) n ON a.id = n.account_id
        WHERE (a.balance - b.balance) <> COALESCE(n.net_amount, 0)
    ) THEN
        v_violations := array_append(v_violations, 'VIOLATION_ASYMMETRIC_TRANSFER: Account balance change does not match the net amount of newly recorded transfers.');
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
