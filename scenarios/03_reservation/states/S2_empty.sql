-- State S2 (empty flight): Alice's reservation on TK-1923 does not exist, so TK-1923 is empty.
DELETE FROM reservations WHERE flight_id = 1 AND seat_number = '1A';
UPDATE flights SET reserved_count = 0 WHERE flight_number = 'TK-1923';
