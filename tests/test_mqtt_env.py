"""The virtual environmental stations follow the time of day, and survive a restart."""

import random
import time

import common
from devices.mqtt_env import ENV_INTERVAL, EnvStation


def readings_at(hour, monkeypatch):
    random.seed(1)
    monkeypatch.setattr(time, "time", lambda: hour * 3600)
    return EnvStation("ENV-001").next_message()["readings"]


def test_afternoon_is_hotter_and_drier_than_early_morning(monkeypatch):
    morning, afternoon = readings_at(5, monkeypatch), readings_at(14, monkeypatch)
    assert afternoon["temperature_c"] > morning["temperature_c"] + 5
    assert afternoon["humidity_pct"] < morning["humidity_pct"] - 15


def test_co2_is_higher_when_people_are_home(monkeypatch):
    assert readings_at(20, monkeypatch)["co2_ppm"] > readings_at(12, monkeypatch)["co2_ppm"] + 200


def test_restarted_device_is_not_treated_as_duplicate(tmp_path, monkeypatch):
    """A device restart must not re-use seq numbers (bug found in Docker: recreated
    containers restarted at seq 1 and every new reading was rejected as a duplicate)."""
    store = common.Store(str(tmp_path / "test.db"))

    def store_msg(msg):
        recs = common.records_from_json(msg, "env", "mqtt", "gw", msg["ts"])
        return store.write(recs)

    monkeypatch.setattr(common.time, "time", lambda: 1_000_000.0)
    first_boot = EnvStation("ENV-001")
    for _ in range(5):  # 5 readings, then the container is recreated
        store_msg(first_boot.next_message())

    monkeypatch.setattr(common.time, "time", lambda: 1_000_010.0)  # 10 s later
    second_boot = EnvStation("ENV-001")
    result = store_msg(second_boot.next_message())
    assert result.duplicates == 0 and result.stored == 3
    store.close()


def test_a_crowded_room_passes_the_co2_limit_slowly_and_clears():
    random.seed(1)
    room = EnvStation("ENV-001")
    room.crowded.every_s = float("inf")  # only when we say so
    room.crowded.left_s = 3600
    co2 = [room.next_message()["readings"]["co2_ppm"] for _ in range(int(7200 / ENV_INTERVAL))]
    assert max(co2) > 1500                   # the dashboard's alarm limit
    assert max(co2[:int(60 / ENV_INTERVAL)]) < 1500  # it builds up, it does not jump
    assert co2[-1] < 1200
