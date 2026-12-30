-- This is the PostgreSQL database schema for the Esports Room Booking System. This defines its structure.
-- SQL statements put in here must also be executed manually in the Neon SQL Editor.
-- Neon Console: https://console.neon.tech/


-- Defines the available user permission levels
CREATE TABLE IF NOT EXISTS roles (
    role_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    role_name VARCHAR(50) NOT NULL UNIQUE
);

-- Default roles for booking system
INSERT INTO roles (role_name)
VALUES ('user'), ('admin')
ON CONFLICT (role_name) DO NOTHING;

----------------------------------------

-- Stores registered users and their info 
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    firebase_uid VARCHAR(255) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    role_id INTEGER NOT NULL REFERENCES roles(role_id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

----------------------------------------

-- Stores PC information
CREATE TABLE IF NOT EXISTS pcs (
    pc_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pc_number INTEGER NOT NULL UNIQUE CHECK (pc_number > 0),
    is_operational BOOLEAN NOT NULL DEFAULT TRUE
);

----------------------------------------

-- Stores individual, practice and whole-room event bookings
CREATE TABLE IF NOT EXISTS bookings (
    booking_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id),
    booking_type VARCHAR(20) NOT NULL
        CHECK (booking_type IN ('individual', 'practice', 'event')),
    title VARCHAR(150) NOT NULL,
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'confirmed'
        CHECK (status IN ('confirmed', 'cancelled')),
        cancellation_reason VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (end_time > start_time)
);

-- Associates individual PCs with bookings
CREATE TABLE IF NOT EXISTS booking_pcs (
    booking_id INTEGER NOT NULL REFERENCES bookings(booking_id),
    pc_id INTEGER NOT NULL REFERENCES pcs(pc_id),

    PRIMARY KEY (booking_id, pc_id)
);

----------------------------------------

-- Stores room opening hours and booking restrictions that can be configured by admins
CREATE TABLE IF NOT EXISTS booking_settings (
    settings_id INTEGER PRIMARY KEY CHECK (settings_id = 1),
    opening_time TIME NOT NULL,
    closing_time TIME NOT NULL,
    min_duration_minutes INTEGER NOT NULL CHECK (min_duration_minutes > 0),
    max_duration_minutes INTEGER NOT NULL,
    booking_interval_minutes INTEGER NOT NULL CHECK (booking_interval_minutes > 0),
    advance_booking_days INTEGER NOT NULL CHECK (advance_booking_days > 0),
    max_practice_pcs INTEGER NOT NULL DEFAULT 6

    CHECK (max_practice_pcs >= 2),
    CHECK (closing_time > opening_time),
    CHECK (max_duration_minutes >= min_duration_minutes)
);

----------------------------------------

-- CURRENT Default booking settings (*Can be updated in the future*)
INSERT INTO booking_settings (
    settings_id,
    opening_time,
    closing_time,
    min_duration_minutes,
    max_duration_minutes,
    booking_interval_minutes,
    advance_booking_days,
    max_practice_pcs
)
VALUES (1, '09:00', '22:00', 30, 180, 30, 14, 6)
ON CONFLICT (settings_id) DO NOTHING;

-----------------------------------------

-- The Esports room with its 18 PCs numbered 1-18
INSERT INTO pcs (pc_number)
SELECT generate_series(1, 18)
ON CONFLICT (pc_number) DO NOTHING;