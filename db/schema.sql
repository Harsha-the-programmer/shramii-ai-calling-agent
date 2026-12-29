-- Running this file deletes the old mock data and creates empty tables.
DROP TABLE IF EXISTS schedule, call_responses, waiting_list, visits, slots, technicians, customers;

CREATE TABLE customers (
    id          SERIAL PRIMARY KEY,
    name        TEXT NOT NULL,
    phone       TEXT NOT NULL UNIQUE,
    address     TEXT NOT NULL,
    do_not_call BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE technicians (
    id   SERIAL PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE slots (
    id         INTEGER PRIMARY KEY,
    label      TEXT NOT NULL UNIQUE,
    start_time TIME NOT NULL,
    end_time   TIME NOT NULL
);

-- A visit is the job: who needs a repair, and where the booking stands.
CREATE TABLE visits (
    id          SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    visit_date  DATE NOT NULL,
    appliance   TEXT NOT NULL,
    problem     TEXT,
    landmark    TEXT,
    status      TEXT NOT NULL DEFAULT 'booked' CHECK (status IN
                ('booked', 'confirmed', 'cancelled', 'needs_confirmation', 'needs_human'))
);

CREATE TABLE waiting_list (
    id                SERIAL PRIMARY KEY,
    customer_id       INTEGER NOT NULL UNIQUE REFERENCES customers(id),
    appliance         TEXT NOT NULL,
    preferred_slot_id INTEGER REFERENCES slots(id),   -- NULL means any slot
    status            TEXT NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'assigned'))
);

CREATE TABLE call_responses (
    id          SERIAL PRIMARY KEY,
    visit_id    INTEGER NOT NULL REFERENCES visits(id),
    attempt     INTEGER NOT NULL,
    key_pressed TEXT,                                 -- NULL when nobody answered
    outcome     TEXT NOT NULL CHECK (outcome IN
                ('confirm', 'cancel', 'reschedule', 'no_answer', 'wrong_key')),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- The schedule says which technician and slot a visit uses.
-- active = TRUE means the slot is taken. To free it, set active = FALSE.
CREATE TABLE schedule (
    id            SERIAL PRIMARY KEY,
    visit_id      INTEGER NOT NULL REFERENCES visits(id),
    technician_id INTEGER NOT NULL REFERENCES technicians(id),
    visit_date    DATE NOT NULL,
    slot_id       INTEGER NOT NULL REFERENCES slots(id),
    active        BOOLEAN NOT NULL DEFAULT TRUE,
    reason        TEXT NOT NULL
);

-- Double-booking protection: one active booking per technician, date and slot.
CREATE UNIQUE INDEX one_booking_per_technician_slot
    ON schedule (technician_id, visit_date, slot_id) WHERE active;

-- A visit can hold only one active place at a time.
CREATE UNIQUE INDEX one_active_place_per_visit
    ON schedule (visit_id) WHERE active;
