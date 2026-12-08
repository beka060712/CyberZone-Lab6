-- Educational SQLite schema for the report. The Flask app still uses MemoryRepository.
-- Open a fresh database and enable foreign keys on every connection.
PRAGMA foreign_keys = ON;
BEGIN;

CREATE TABLE zones (
    name TEXT PRIMARY KEY NOT NULL CHECK(length(trim(name)) > 0),
    description TEXT NOT NULL
);

CREATE TABLE users (
    id INTEGER PRIMARY KEY CHECK(id > 0),
    name TEXT NOT NULL CHECK(length(trim(name)) > 0),
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'player'
        CHECK(role IN ('player', 'admin', 'boss')),
    zone TEXT REFERENCES zones(name) ON DELETE RESTRICT
);

CREATE TABLE computers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    zone TEXT NOT NULL REFERENCES zones(name) ON DELETE RESTRICT,
    ram INTEGER NOT NULL CHECK(typeof(ram) = 'integer' AND ram BETWEEN 4 AND 256),
    ready INTEGER NOT NULL DEFAULT 1 CHECK(ready IN (0, 1)),
    note TEXT NOT NULL DEFAULT ''
);

CREATE TABLE tariffs (
    id INTEGER PRIMARY KEY,
    zone TEXT NOT NULL REFERENCES zones(name) ON DELETE RESTRICT,
    title TEXT NOT NULL,
    minutes INTEGER NOT NULL CHECK(typeof(minutes) = 'integer' AND minutes > 0),
    price INTEGER NOT NULL CHECK(typeof(price) = 'integer' AND price > 0)
);

CREATE TABLE bookings (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    pc_id INTEGER NOT NULL REFERENCES computers(id) ON DELETE RESTRICT,
    tariff_id INTEGER NOT NULL REFERENCES tariffs(id) ON DELETE RESTRICT,
    start TEXT NOT NULL,
    end TEXT NOT NULL,
    cost INTEGER NOT NULL CHECK(typeof(cost) = 'integer' AND cost > 0),
    state TEXT NOT NULL DEFAULT 'waiting'
        CHECK(state IN ('waiting', 'confirmed', 'active', 'done')),
    started TEXT,
    finished TEXT,
    CHECK(end > start)
);

CREATE TABLE payments (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    amount INTEGER NOT NULL CHECK(typeof(amount) = 'integer' AND amount != 0),
    at TEXT NOT NULL,
    booking_id INTEGER UNIQUE REFERENCES bookings(id) ON DELETE RESTRICT,
    CHECK(booking_id IS NULL OR amount < 0)
);

-- A technical table for repeated top-up protection, in addition to the six models.
CREATE TABLE receipts (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    receipt TEXT NOT NULL CHECK(length(receipt) = 32),
    PRIMARY KEY(user_id, receipt)
);

CREATE INDEX idx_bookings_pc_time ON bookings(pc_id, start, end);
CREATE INDEX idx_payments_user_time ON payments(user_id, at);
COMMIT;

-- Datetimes use one fixed format: YYYY-MM-DDTHH:MM:SS, club local time UTC+5.
-- Role permissions, matching tariff/PC zone, time overlap, payment ownership,
-- session transitions, and sufficient balance must also be checked by services.
