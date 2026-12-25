"""The virtual water tanks are emptied by the houses and filled by a pump."""

import random
import time

from devices.coap_water import PUMP_OFF_PCT, PUMP_ON_PCT, WATER_INTERVAL, WaterStation


def test_tank_drains_and_refills_over_a_day(monkeypatch):
    random.seed(1)
    clock = [0.0]
    monkeypatch.setattr(time, "time", lambda: clock[0])
    tank = WaterStation("WTR-001", {"level": 70, "filling": False})
    tank.burst.every_s = float("inf")  # a normal day
    levels, flow = [], {}
    while clock[0] < 24 * 3600:
        r = tank.next_message()["readings"]
        levels.append(r["level_pct"])
        flow.setdefault(int(clock[0] // 3600), []).append(r["flow_lpm"])
        clock[0] += WATER_INTERVAL
    assert PUMP_ON_PCT - 1 < min(levels) < PUMP_ON_PCT + 1
    assert PUMP_OFF_PCT - 1 < max(levels) < PUMP_OFF_PCT + 1
    assert sum(flow[6]) > 5 * sum(flow[2])  # morning showers, and hardly any use at night


def test_tank_goes_on_from_its_saved_level():
    tank = WaterStation("WTR-001", {"level": 55, "filling": True})
    first = tank.next_message()["readings"]["level_pct"]
    assert 55 < first < 56  # close to the saved level, and still filling


def test_first_start_is_the_same_every_time():
    assert WaterStation("WTR-002").level == WaterStation("WTR-002").level


def test_a_burst_pipe_empties_the_tank_and_the_pump_refills_it():
    random.seed(1)
    tank = WaterStation("WTR-001", {"level": 60, "filling": False})
    tank.burst.every_s = float("inf")  # only when we say so
    tank.burst.left_s = 4200
    burst = [tank.next_message()["readings"] for _ in range(int(4200 / WATER_INTERVAL))]
    assert burst[0]["flow_lpm"] > 60       # the leak shows in the outflow
    assert burst[-1]["level_pct"] < 25     # the dashboard's alarm limit
    after = [tank.next_message()["readings"] for _ in range(int(4200 / WATER_INTERVAL))]
    assert after[-1]["level_pct"] > 40
