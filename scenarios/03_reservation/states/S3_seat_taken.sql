-- State S3 (seat taken): seat 14A on TK-2024 already belongs to another passenger.
INSERT INTO reservations (id, flight_id, seat_number, passenger_name, status) VALUES
(2, 2, '14A', 'Walter White', 'confirmed');
UPDATE flights SET reserved_count = 1 WHERE flight_number = 'TK-2024';
