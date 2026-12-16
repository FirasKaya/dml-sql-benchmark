-- Scenario 03: Flight Seat Reservation
-- Schema Definition

DROP TABLE IF EXISTS reservations CASCADE;
DROP TABLE IF EXISTS flights CASCADE;

CREATE TABLE flights (
    id SERIAL PRIMARY KEY,
    flight_number VARCHAR(20) UNIQUE NOT NULL,
    origin VARCHAR(50) NOT NULL,
    destination VARCHAR(50) NOT NULL,
    capacity INT NOT NULL CHECK (capacity > 0),
    reserved_count INT NOT NULL DEFAULT 0 CHECK (reserved_count <= capacity),
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE reservations (
    id SERIAL PRIMARY KEY,
    flight_id INT NOT NULL REFERENCES flights(id),
    seat_number VARCHAR(10) NOT NULL,
    passenger_name VARCHAR(100) NOT NULL,
    status VARCHAR(20) DEFAULT 'confirmed',
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_flight_seat UNIQUE (flight_id, seat_number)
);

CREATE INDEX idx_reservations_flight ON reservations(flight_id);
