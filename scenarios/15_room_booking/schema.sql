-- Scenario 15: Meeting Room Booking
-- Schema Definition (this file is shown to the model; source and design: 15_room_booking/build_family.py)

DROP TABLE IF EXISTS bookings CASCADE;
DROP TABLE IF EXISTS teams CASCADE;
DROP TABLE IF EXISTS rooms CASCADE;

CREATE TABLE rooms (
    room_code  VARCHAR(5) PRIMARY KEY,
    building   VARCHAR(10) NOT NULL,
    seats      INT NOT NULL
);

CREATE TABLE teams (
    team_name    VARCHAR(10) PRIMARY KEY,
    max_per_day  INT NOT NULL                   -- bookings a team may hold on one day
);

CREATE TABLE bookings (
    booking_id  SERIAL PRIMARY KEY,
    room_code   VARCHAR(5) NOT NULL REFERENCES rooms (room_code),
    day         VARCHAR(3) NOT NULL CHECK (day IN ('MON', 'TUE', 'WED')),
    hour        INT NOT NULL CHECK (hour BETWEEN 8 AND 17),     -- a booking takes one full hour
    team_name   VARCHAR(10) NOT NULL REFERENCES teams (team_name),
    attendees   INT NOT NULL CHECK (attendees > 0),
    UNIQUE (room_code, day, hour)
);
