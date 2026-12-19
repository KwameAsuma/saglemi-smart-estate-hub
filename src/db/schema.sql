-- Saglemi canonical schema (THE contract, see docs/schema.md).
-- Every gateway writes through common.Store.write; no other code writes these tables.

-- WAL lets several gateway processes write while readers (dashboard) keep reading.
PRAGMA journal_mode = WAL;

-- One row per (device, metric, sequence number): the canonical record.
CREATE TABLE IF NOT EXISTS readings (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id     TEXT    NOT NULL,              -- e.g. ENV-001, preserved exactly
    subsystem     TEXT    NOT NULL CHECK (subsystem IN ('env', 'water', 'power', 'gate')),
    protocol      TEXT    NOT NULL CHECK (protocol  IN ('mqtt', 'coap', 'modbus', 'http')),
    gateway_id    TEXT    NOT NULL,              -- which gateway translated it
    metric        TEXT    NOT NULL,              -- e.g. temperature_c
    value         REAL    NOT NULL,
    unit          TEXT    NOT NULL,              -- e.g. C, %, ppm, V
    seq           INTEGER NOT NULL,              -- per-device counter set by the device
    device_ts     REAL    NOT NULL,              -- epoch s, device produced the reading
    gateway_rx_ts REAL    NOT NULL,              -- epoch s, gateway received raw payload
    gateway_tx_ts REAL    NOT NULL               -- epoch s, gateway committed the row
);

-- Duplicate rejection: the same device/metric/seq can only be stored once.
-- INSERT OR IGNORE relies on this index.
CREATE UNIQUE INDEX IF NOT EXISTS ux_readings_device_metric_seq
    ON readings (device_id, metric, seq);

-- Every record a gateway saw, INCLUDING duplicates that the unique index dropped,
-- so the Semester 2 consistency experiment can count them.
CREATE TABLE IF NOT EXISTS ingest_log (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id     TEXT    NOT NULL,
    subsystem     TEXT    NOT NULL,
    protocol      TEXT    NOT NULL,
    gateway_id    TEXT    NOT NULL,
    metric        TEXT    NOT NULL,
    seq           INTEGER NOT NULL,
    device_ts     REAL    NOT NULL,
    gateway_rx_ts REAL    NOT NULL,
    logged_ts     REAL    NOT NULL,              -- when this log row was written
    duplicate     INTEGER NOT NULL DEFAULT 0,    -- 1 = already stored, row was ignored
    out_of_order  INTEGER NOT NULL DEFAULT 0     -- 1 = seq lower than one already stored
);

CREATE INDEX IF NOT EXISTS ix_ingest_log_protocol ON ingest_log (protocol);
