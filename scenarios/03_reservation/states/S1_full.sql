-- State S1 (full flights): TK-1923 is full (1A Alice, 1B Zoe); TK-2024 has capacity 2 and is full (10A, 10B).
INSERT INTO reservations (id, flight_id, seat_number, passenger_name, status) VALUES
(2, 1, '1B', 'Zoe Adams', 'confirmed'),
(3, 2, '10A', 'Yusuf Kaya', 'confirmed'),
(4, 2, '10B', 'Xu Li', 'confirmed');
UPDATE flights SET reserved_count = 2 WHERE flight_number = 'TK-1923';
UPDATE flights SET capacity = 2, reserved_count = 2 WHERE flight_number = 'TK-2024';
