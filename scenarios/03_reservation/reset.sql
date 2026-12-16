-- Scenario 03: Flight Seat Reservation
-- Reset Script (Executed before each candidate evaluation)

TRUNCATE TABLE reservations, flights RESTART IDENTITY CASCADE;

INSERT INTO flights (id, flight_number, origin, destination, capacity, reserved_count) VALUES
(1, 'TK-1923', 'Ankara', 'Istanbul', 2, 1),
(2, 'TK-2024', 'Istanbul', 'Izmir', 100, 0);

INSERT INTO reservations (id, flight_id, seat_number, passenger_name, status) VALUES
(1, 1, '1A', 'Alice Smith', 'confirmed');

SELECT setval('flights_id_seq', (SELECT MAX(id) FROM flights));
SELECT setval('reservations_id_seq', (SELECT MAX(id) FROM reservations));
