-- Scenario 03: Flight Seat Reservation
-- Invariant (Application Domain Rule) Validation Functions

CREATE OR REPLACE FUNCTION check_reservation_invariants()
RETURNS jsonb AS $$
DECLARE
    v_over_capacity_count INT;
    v_mismatch_count INT;
    v_duplicate_seats_count INT;
    v_result jsonb;
    v_violations text[] := ARRAY[]::text[];
BEGIN
    -- 1. Rule: Reserved seat count must never exceed flight capacity (reserved_count <= capacity)
    SELECT COUNT(*) INTO v_over_capacity_count
    FROM flights
    WHERE reserved_count > capacity;

    IF v_over_capacity_count > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_OVER_CAPACITY: More seats reserved than maximum flight capacity.');
    END IF;

    -- 2. Rule: flights.reserved_count must strictly match count of confirmed reservations
    SELECT COUNT(*) INTO v_mismatch_count
    FROM flights f
    LEFT JOIN (
        SELECT flight_id, COUNT(*) AS active_res
        FROM reservations
        WHERE lower(status) = 'confirmed'
        GROUP BY flight_id
    ) r ON f.id = r.flight_id
    WHERE f.reserved_count <> COALESCE(r.active_res, 0);

    IF v_mismatch_count > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_COUNT_MISMATCH: Flight reserved_count does not match confirmed reservation records.');
    END IF;

    -- 3. Rule: Double booking prevention (Duplicate seat assignment)
    SELECT COUNT(*) INTO v_duplicate_seats_count
    FROM (
        SELECT flight_id, seat_number
        FROM reservations
        WHERE lower(status) = 'confirmed'
        GROUP BY flight_id, seat_number
        HAVING COUNT(*) > 1
    ) dup;

    IF v_duplicate_seats_count > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_DOUBLE_BOOKING: The same seat was assigned to multiple passengers.');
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
