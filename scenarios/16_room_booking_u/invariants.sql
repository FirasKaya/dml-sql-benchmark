-- Scenario 15/16: Meeting Room Booking
-- Invariant (Application Domain Rule) Validation Functions (the same for the constrained and the unconstrained schema)

CREATE OR REPLACE FUNCTION check_booking_rules()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    IF EXISTS (SELECT 1 FROM bookings GROUP BY room_code, day, hour HAVING count(*) > 1) THEN
        v_violations := array_append(v_violations, 'BOOKING_DOUBLE: a room is booked twice for the same hour.');
    END IF;
    IF EXISTS (SELECT 1 FROM bookings b JOIN rooms r ON r.room_code = b.room_code WHERE b.attendees > r.seats) THEN
        v_violations := array_append(v_violations, 'BOOKING_SEATS: a booking has more attendees than the room has seats.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM bookings b JOIN teams t ON t.team_name = b.team_name
        GROUP BY b.team_name, b.day, t.max_per_day HAVING count(*) > t.max_per_day
    ) THEN
        v_violations := array_append(v_violations, 'BOOKING_TEAM_LIMIT: a team holds more bookings on a day than max_per_day.');
    END IF;
    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;
