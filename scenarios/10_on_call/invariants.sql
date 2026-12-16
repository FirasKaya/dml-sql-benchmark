-- Scenario 10: Hospital On-Call Scheduling
-- Invariant (Application Domain Rule) Validation Functions. The on-call bounds span several rows, so no
-- table constraint can enforce them (the write-skew example of Kleppmann 2017, ch. 7).

CREATE OR REPLACE FUNCTION check_on_call_rules()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    IF EXISTS (
        SELECT 1 FROM shifts s
        WHERE (SELECT count(*) FROM assignments a WHERE a.shift_id = s.shift_id AND a.on_call) < s.min_on_call
    ) THEN
        v_violations := array_append(v_violations, 'ONCALL_MIN: a shift has fewer doctors on call than min_on_call.');
    END IF;

    IF EXISTS (
        SELECT 1 FROM shifts s
        WHERE (SELECT count(*) FROM assignments a WHERE a.shift_id = s.shift_id AND a.on_call) > s.max_on_call
    ) THEN
        v_violations := array_append(v_violations, 'ONCALL_MAX: a shift has more doctors on call than max_on_call.');
    END IF;

    IF EXISTS (
        SELECT 1 FROM assignments a
        JOIN doctors d ON d.doctor_id = a.doctor_id
        JOIN shifts s ON s.shift_id = a.shift_id
        WHERE a.on_call AND d.specialty <> s.ward
    ) THEN
        v_violations := array_append(v_violations, 'ONCALL_SPECIALTY: a doctor is on call for a ward outside the doctor''s specialty.');
    END IF;

    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;
