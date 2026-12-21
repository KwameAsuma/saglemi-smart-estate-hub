"""Shared code for every Saglemi device and gateway.

What lives here:
  * env helpers      - read configuration from environment variables with defaults
  * METRICS          - the agreed metric names and units per subsystem (the contract)
  * Record           - one canonical reading (one metric of one device at one seq)
  * records_from_json- shared decode for the JSON payloads used by MQTT, CoAP and HTTP
  * Store            - the ONLY code allowed to write readings to SQLite
  * wander, daily    - realistic simulated values: small changes, and a time of day
  * Fault            - something that goes wrong now and then, which raises the alarms
  * load_state, save_state - what a tank or meter remembers over a restart
  * fault_delays     - fault injection (duplicates and delays) used by the devices
  * send_copies      - show a new reading now, or late, as fault_delays decides

Team rule (docs/schema.md): all gateways write through Store.write. Never write SQL for
readings anywhere else.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import random
import sqlite3
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

SCHEMA_PATH = Path(__file__).parent / "db" / "schema.sql"


# --------------------------------------------------------------------------
# Configuration helpers
# --------------------------------------------------------------------------
def env_str(name: str, default: str) -> str:
    return os.environ.get(name, default)


def env_int(name: str, default: int) -> int:
    return int(os.environ.get(name, default))


def env_float(name: str, default: float) -> float:
    return float(os.environ.get(name, default))


def own_ipv4(setting: str) -> str:
    """Resolve the CoAP bind setting. "auto" -> this machine's/container's own IPv4
    address (in Docker, the container's address on the project network). Any other
    value is returned unchanged. Needed because aiocoap's IPv4 fallback transport
    refuses 0.0.0.0 and wants a concrete address, and container IPs are not fixed."""
    if setting != "auto":
        return setting
    import socket
    return socket.gethostbyname(socket.gethostname())


def setup_logging(name: str) -> logging.Logger:
    """Plain timestamped logs; Docker captures stdout so `docker compose logs` works."""
    logging.basicConfig(
        level=env_str("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )
    return logging.getLogger(name)


# --------------------------------------------------------------------------
# The contract: subsystems, protocols, metrics and units
# --------------------------------------------------------------------------
# subsystem -> {metric name: unit}. Changing this changes the schema contract.
METRICS: dict[str, dict[str, str]] = {
    "env": {"temperature_c": "C", "humidity_pct": "%", "co2_ppm": "ppm"},
    "water": {"level_pct": "%", "flow_lpm": "L/min", "pressure_kpa": "kPa"},
    "power": {"voltage_v": "V", "current_a": "A", "power_w": "W", "energy_wh": "Wh"},
    "gate": {"vehicle_count": "veh", "queue_length": "veh", "barrier_open": "bool"},
}

# Device ID prefix per subsystem, e.g. ENV-001.
PREFIX = {"env": "ENV", "water": "WTR", "power": "PWR", "gate": "GATE"}


def device_id(subsystem: str, number: int) -> str:
    """Build a device ID such as ENV-001 (3-digit zero padding)."""
    return f"{PREFIX[subsystem]}-{number:03d}"


def device_ids(subsystem: str, count: int) -> list[str]:
    return [device_id(subsystem, n) for n in range(1, count + 1)]


def wander(value: float, normal: float, noise: float, low: float, high: float,
           pull: float = 0.05) -> float:
    """Next value of a simulated sensor: a random step, plus a gentle pull back toward
    the device's normal level, kept between low and high.

    Without the pull (a plain random walk) values drift away for good and end up stuck
    at low or high after an hour or two, which no real tank, meter or room does.
    With pull = 0.05 the value spreads about noise / sqrt(2 x pull) = 3 x noise
    around `normal`, and still has the occasional excursion that raises an alert.
    """
    step = pull * (normal - value) + random.gauss(0, noise)
    return min(high, max(low, value + step))


def daily(points: list[tuple[float, float]], now: float) -> float:
    """The normal value at this time of day. points = (hour, value) in order of hour;
    between two points the value changes in a straight line, and the last point runs on
    to the first one of the next day.

    Hours are UTC, which is also the local time in Ghana all year round.
    """
    hour = now / 3600 % 24
    # Repeat the last point a day earlier and the first a day later: no gap at midnight.
    (last_h, last_v), (first_h, first_v) = points[-1], points[0]
    around = [(last_h - 24, last_v), *points, (first_h + 24, first_v)]
    for (h1, v1), (h2, v2) in zip(around, around[1:]):
        if h1 <= hour <= h2:
            return v1 + (v2 - v1) * (hour - h1) / (h2 - h1)
    raise ValueError("points must be in order of hour, from 0 to 24")


class Fault:
    """Something that goes wrong now and then and ends by itself: a burst pipe, a barrier
    that sticks. This is what makes the alarms go off: the device really produces the
    unusual reading, and nobody writes an alarm by hand.

    every_s: average time between two faults; lasts_s: (shortest, longest) duration."""

    def __init__(self, every_s: float, lasts_s: tuple[float, float]):
        self.every_s, self.lasts_s = every_s, lasts_s
        self.left_s = 0.0  # how long the fault that is going on will still last

    def active(self, step_s: float) -> bool:
        """Call once per reading; step_s = time since the previous one."""
        if self.left_s <= 0 and random.random() < step_s / self.every_s:
            self.left_s = random.uniform(*self.lasts_s)
        going_on = self.left_s > 0
        self.left_s -= step_s
        return going_on


def device_character(dev_id: str) -> random.Random:
    """Random numbers that are the same at every start for this device ID. Used for what
    is fixed about a device (a warm room, a large household), so a restart does not turn
    it into a different device."""
    return random.Random(dev_id)


def load_state(name: str) -> dict:
    """What the devices of this program last saved with save_state ({} the first time)."""
    folder = env_str("STATE_DIR", "")
    path = Path(folder) / f"{name}.json"
    if not folder or not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except ValueError:
        logging.getLogger(name).warning("%s is not readable, starting fresh", path)
        return {}


def save_state(name: str, state: dict) -> None:
    """Remember values over a restart, as a real energy meter does in its own memory.
    Without STATE_DIR nothing is saved (tests, a quick local run)."""
    folder = env_str("STATE_DIR", "")
    if not folder:
        return
    path = Path(folder) / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write a second file and swap it in: a stop halfway cannot leave half a file.
    new = path.with_suffix(".new")
    new.write_text(json.dumps(state))
    os.replace(new, path)


def initial_seq() -> int:
    """Where a device's seq counter starts: its boot time in epoch seconds.

    Starting at 0 would break after a restart: the device would re-use seq numbers
    already in the database, and the unique index would reject its NEW readings as
    duplicates. Starting at the boot second means a restarted device always continues
    from a higher number, as long as it makes at most one reading per second on
    average (all default intervals are >= 1 s). Epoch seconds also fit Modbus's
    32-bit seq registers.
    """
    return int(time.time())


@dataclass
class Record:
    """One canonical reading. One device message usually becomes several Records
    (one per metric), all sharing the same seq and device_ts."""

    device_id: str
    subsystem: str
    protocol: str
    gateway_id: str
    metric: str
    value: float
    unit: str
    seq: int
    device_ts: float
    gateway_rx_ts: float


def records_from_json(
    msg: dict, subsystem: str, protocol: str, gateway_id: str, rx_ts: float
) -> list[Record]:
    """Turn the JSON message our MQTT, CoAP and HTTP devices send into Records.

    Message shape (same for all three protocols, so one decoder is enough):
        {"device_id": "ENV-001", "seq": 12, "ts": 1764560000.12,
         "readings": {"temperature_c": 28.4, "humidity_pct": 71.0, "co2_ppm": 450}}

    Unknown metrics raise ValueError: we would rather reject a message loudly than
    store a metric that is not in the contract.
    """
    if not isinstance(msg, dict):
        # e.g. the payload was "null" or a number: reject it like any other bad message
        raise ValueError(f"expected a JSON object, got {type(msg).__name__}")
    units = METRICS[subsystem]
    records = []
    for metric, value in msg["readings"].items():
        if metric not in units:
            raise ValueError(f"unknown metric {metric!r} for subsystem {subsystem}")
        records.append(
            Record(
                device_id=str(msg["device_id"]),  # preserved exactly, never reformatted
                subsystem=subsystem,
                protocol=protocol,
                gateway_id=gateway_id,
                metric=metric,
                value=float(value),
                unit=units[metric],
                seq=int(msg["seq"]),
                device_ts=float(msg["ts"]),
                gateway_rx_ts=rx_ts,
            )
        )
    return records


# --------------------------------------------------------------------------
# Store: the one shared writer
# --------------------------------------------------------------------------
@dataclass
class WriteResult:
    stored: int = 0
    duplicates: int = 0
    out_of_order: int = 0


class Store:
    """Writes canonical Records to SQLite.

    * Thread-safe: one connection guarded by a lock (paho-mqtt calls us from its
      network thread, asyncio gateways from the event loop).
    * Several gateway PROCESSES share one DB file: WAL mode + timeout=30 makes
      them wait for each other instead of failing with "database is locked".
    * Duplicates: INSERT OR IGNORE + the unique index on (device_id, metric, seq).
      If rowcount is 0 the row already existed -> duplicate.
    * Out of order: a record whose seq is LOWER than the highest seq already stored
      for that device/metric arrived late.
    * Every record (duplicate or not) is also written to ingest_log.
    """

    def __init__(self, db_path: str | None = None):
        self.db_path = db_path or env_str("DB_PATH", "/data/saglemi.db")
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        # isolation_level=None: we open transactions ourselves with BEGIN IMMEDIATE.
        self.conn = sqlite3.connect(
            self.db_path, timeout=30, check_same_thread=False, isolation_level=None
        )
        self.lock = threading.Lock()
        with self.lock:
            self.conn.executescript(SCHEMA_PATH.read_text())
            # SQLite's recommended setting for WAL mode: no fsync on every commit
            # (measured ~1 ms each on the Docker volume). Still safe if a process
            # crashes; only a power cut can lose the last commit. Fine for a testbed.
            self.conn.execute("PRAGMA synchronous = NORMAL")

    def _insert(self, r: Record, now: float) -> tuple[int | None, bool]:
        """Store one record and note it in ingest_log, inside the transaction of write().
        Returns (rowid of the new reading, or None for a duplicate; arrived out of order?)."""
        max_seq = self.conn.execute(
            "SELECT MAX(seq) FROM readings WHERE device_id = ? AND metric = ?",
            (r.device_id, r.metric),
        ).fetchone()[0]
        cur = self.conn.execute(
            "INSERT OR IGNORE INTO readings (device_id, subsystem, protocol,"
            " gateway_id, metric, value, unit, seq, device_ts, gateway_rx_ts,"
            " gateway_tx_ts) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (r.device_id, r.subsystem, r.protocol, r.gateway_id, r.metric,
             r.value, r.unit, r.seq, r.device_ts, r.gateway_rx_ts, now),
        )
        rowid = cur.lastrowid if cur.rowcount else None  # rowcount 0 = it was there already
        out_of_order = rowid is not None and max_seq is not None and r.seq < max_seq
        self.conn.execute(
            "INSERT INTO ingest_log (device_id, subsystem, protocol, gateway_id,"
            " metric, seq, device_ts, gateway_rx_ts, logged_ts, duplicate,"
            " out_of_order) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (r.device_id, r.subsystem, r.protocol, r.gateway_id, r.metric,
             r.seq, r.device_ts, r.gateway_rx_ts, now, int(rowid is None), int(out_of_order)),
        )
        return rowid, out_of_order

    def write(self, records: list[Record]) -> WriteResult:
        """Store one message's records in ONE short transaction."""
        result = WriteResult()
        if not records:
            return result
        with self.lock:
            # BEGIN IMMEDIATE takes the write lock now, so the "max seq" check and
            # the insert cannot be interleaved with another gateway's write.
            self.conn.execute("BEGIN IMMEDIATE")
            try:
                now = time.time()
                stored_ids = []  # rowids of the readings this message added
                for r in records:
                    rowid, out_of_order = self._insert(r, now)
                    if rowid is None:
                        result.duplicates += 1
                    else:
                        stored_ids.append(rowid)
                    result.out_of_order += out_of_order
                result.stored = len(stored_ids)
                # gateway_tx_ts is taken as late as possible: after the lock wait, the
                # duplicate checks and every insert, right before COMMIT. So the
                # gateway latency includes all of the database work for this message.
                tx_ts = time.time()
                self.conn.executemany("UPDATE readings SET gateway_tx_ts = ? WHERE rowid = ?",
                                      [(tx_ts, rowid) for rowid in stored_ids])
                self.conn.execute("COMMIT")
            except Exception:
                self.conn.execute("ROLLBACK")
                raise
        return result

    def close(self) -> None:
        with self.lock:
            self.conn.close()


# --------------------------------------------------------------------------
# Fault injection (used by devices; for the Semester 2 consistency experiment)
# --------------------------------------------------------------------------
# Running totals of what fault_delays decided in THIS process (one device service).
# Experiment 5c compares these injected rates with what the gateways detected.
FAULT_COUNTS = {"readings": 0, "delayed": 0, "duplicated": 0}
_last_fault_log = [0.0]


def fault_delays(rng: random.Random | None = None) -> list[float]:
    """Decide how ONE new reading is sent. Returns a list of delays in seconds,
    one entry per copy that should be sent.

      normal       -> [0.0]                     sent once, now
      DELAY_RATE   -> [d]                       sent once, d seconds late (may
                                                arrive after the next reading)
      DUP_RATE     -> [first, d2]               sent twice; the second copy
                                                arrives later -> duplicate

    Defaults are 0, so faults are OFF unless an experiment turns them on.
    """
    rng = rng or random
    dup_rate = env_float("DUP_RATE", 0.0)
    delay_rate = env_float("DELAY_RATE", 0.0)
    delay_max = env_float("DELAY_MAX", 5.0)

    first = rng.uniform(0, delay_max) if rng.random() < delay_rate else 0.0
    delays = [first]
    if rng.random() < dup_rate:
        delays.append(first + rng.uniform(0, delay_max))
    FAULT_COUNTS["readings"] += 1
    FAULT_COUNTS["delayed"] += first > 0
    FAULT_COUNTS["duplicated"] += len(delays) > 1
    return delays


def send_copies(expose: Callable, reading) -> None:
    """Let a polled device (CoAP, Modbus, HTTP) show its new reading through `expose`: normally
    once, now. With fault injection a delayed or second copy is exposed later, so a poll can
    see an older seq after a newer one."""
    for delay in fault_delays():
        if delay == 0:
            expose(reading)
        else:
            asyncio.get_running_loop().call_later(delay, expose, reading)


def log_fault_counts(log: logging.Logger, every: float = 5.0) -> None:
    """Log the injected-fault totals (at most every `every` seconds, and only when
    fault injection is on). The experiment harness reads the last such line from
    `docker compose logs` to know what each device actually injected."""
    if env_float("DUP_RATE", 0.0) == 0 and env_float("DELAY_RATE", 0.0) == 0:
        return
    now = time.time()
    if now - _last_fault_log[0] < every:
        return
    _last_fault_log[0] = now
    log.info("fault-stats readings=%d delayed=%d duplicated=%d", FAULT_COUNTS["readings"],
             FAULT_COUNTS["delayed"], FAULT_COUNTS["duplicated"])
