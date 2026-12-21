"""Tests for common.Store: the one shared writer."""

import asyncio
import random
import threading

import pytest

import common
from common import Record, Store


def make(seq: int, device_id: str = "ENV-001", metric: str = "temperature_c") -> Record:
    return Record(
        device_id=device_id, subsystem="env", protocol="mqtt", gateway_id="gw-test",
        metric=metric, value=25.0 + seq, unit="C", seq=seq,
        device_ts=1000.0 + seq, gateway_rx_ts=1000.5 + seq,
    )


@pytest.fixture
def store(tmp_path):
    s = Store(str(tmp_path / "test.db"))
    yield s
    s.close()


def rows(store, sql):
    return store.conn.execute(sql).fetchall()


def test_wal_mode_enabled(store):
    assert rows(store, "PRAGMA journal_mode")[0][0] == "wal"


def test_duplicate_is_rejected(store):
    first = store.write([make(1)])
    second = store.write([make(1)])
    assert (first.stored, first.duplicates) == (1, 0)
    assert (second.stored, second.duplicates) == (0, 1)
    assert rows(store, "SELECT COUNT(*) FROM readings")[0][0] == 1
    # ingest_log still saw both copies, and flagged the second one.
    assert rows(store, "SELECT seq, duplicate FROM ingest_log ORDER BY id") == [(1, 0), (1, 1)]


def test_out_of_order_is_flagged(store):
    store.write([make(1)])
    store.write([make(3)])
    late = store.write([make(2)])  # seq 2 arrives after seq 3
    assert late.stored == 1 and late.out_of_order == 1
    flags = rows(store, "SELECT seq, out_of_order FROM ingest_log ORDER BY id")
    assert flags == [(1, 0), (3, 0), (2, 1)]
    assert rows(store, "SELECT COUNT(*) FROM readings")[0][0] == 3  # late data is kept


def test_late_duplicate_is_duplicate_not_out_of_order(store):
    store.write([make(1)])
    store.write([make(2)])
    again = store.write([make(1)])
    assert again.duplicates == 1 and again.out_of_order == 0


def test_device_id_preserved_exactly(store):
    for dev in ["ENV-001", "WTR-042", "PWR-005", "GATE-003"]:
        store.write([make(1, device_id=dev)])
    stored = [r[0] for r in rows(store, "SELECT device_id FROM readings ORDER BY id")]
    assert stored == ["ENV-001", "WTR-042", "PWR-005", "GATE-003"]


def test_seq_is_per_device_and_metric(store):
    # Same seq on a different device or metric is NOT a duplicate.
    r = store.write([make(1), make(1, device_id="ENV-002"), make(1, metric="humidity_pct")])
    assert r.stored == 3 and r.duplicates == 0


def test_timestamps_and_latency_fields(store):
    store.write([make(5)])
    dev, rx, tx = rows(store, "SELECT device_ts, gateway_rx_ts, gateway_tx_ts FROM readings")[0]
    assert dev <= rx <= tx  # translation latency (tx - rx) is never negative


def test_concurrent_writers_from_threads(store):
    """paho-mqtt writes from its own thread; the lock must keep this safe."""
    def worker(dev):
        for seq in range(50):
            store.write([make(seq, device_id=dev)])

    threads = [threading.Thread(target=worker, args=(f"ENV-{i:03d}",)) for i in range(1, 5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert rows(store, "SELECT COUNT(*) FROM readings")[0][0] == 200


def test_two_store_instances_share_one_file(tmp_path):
    """Two gateway processes = two connections to the same DB file."""
    path = str(tmp_path / "shared.db")
    a, b = Store(path), Store(path)
    a.write([make(1)])
    assert b.write([make(1)]).duplicates == 1
    a.close()
    b.close()


def test_records_from_json_rejects_unknown_metric():
    msg = {"device_id": "ENV-001", "seq": 1, "ts": 1.0, "readings": {"bogus": 1}}
    with pytest.raises(ValueError):
        common.records_from_json(msg, "env", "mqtt", "gw", 2.0)


def test_fault_delays(monkeypatch):
    monkeypatch.setenv("DUP_RATE", "0")
    monkeypatch.setenv("DELAY_RATE", "0")
    assert common.fault_delays(random.Random(1)) == [0.0]
    monkeypatch.setenv("DUP_RATE", "1")
    assert len(common.fault_delays(random.Random(1))) == 2
    monkeypatch.setenv("DUP_RATE", "0")
    monkeypatch.setenv("DELAY_RATE", "1")
    monkeypatch.setenv("DELAY_MAX", "3")
    (d,) = common.fault_delays(random.Random(1))
    assert 0 <= d <= 3


def test_send_copies_shows_the_second_copy_later(monkeypatch):
    shown = []

    async def send(delays):
        monkeypatch.setattr(common, "fault_delays", lambda: delays)
        common.send_copies(shown.append, "reading")
        at_once = len(shown)
        await asyncio.sleep(0.05)
        return at_once, len(shown)

    assert asyncio.run(send([0.0])) == (1, 1)
    shown.clear()
    assert asyncio.run(send([0.0, 0.01])) == (1, 2)


def test_device_id_format():
    assert common.device_ids("gate", 3) == ["GATE-001", "GATE-002", "GATE-003"]
