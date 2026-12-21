"""The shared helpers that make simulated values realistic: time of day, faults and memory."""

import random

import pytest

from common import Fault, daily, device_character, load_state, save_state

HOUR = 3600
CURVE = [(6, 10.0), (18, 20.0)]


@pytest.mark.parametrize("hour, value", [(6, 10), (12, 15), (18, 20), (0, 15), (23.999, 15), (3, 12.5)])
def test_daily_follows_the_points_and_joins_at_midnight(hour, value):
    assert daily(CURVE, hour * HOUR) == pytest.approx(value, abs=0.01)
    assert daily(CURVE, (hour + 24 * 365) * HOUR) == pytest.approx(value, abs=0.01)


def test_a_device_keeps_its_character():
    assert device_character("WTR-001").random() == device_character("WTR-001").random()
    assert device_character("WTR-001").random() != device_character("WTR-002").random()


def test_state_survives_a_restart(tmp_path, monkeypatch):
    monkeypatch.setenv("STATE_DIR", str(tmp_path / "state"))
    assert load_state("power") == {}
    save_state("power", {"PWR-001": 1234.5})
    assert load_state("power") == {"PWR-001": 1234.5}


def test_unreadable_state_starts_fresh(tmp_path, monkeypatch):
    monkeypatch.setenv("STATE_DIR", str(tmp_path))
    (tmp_path / "power.json").write_text('{"PWR-')
    assert load_state("power") == {}


def test_nothing_is_saved_without_a_folder(monkeypatch):
    monkeypatch.delenv("STATE_DIR", raising=False)
    save_state("power", {"PWR-001": 1.0})
    assert load_state("power") == {}


def test_a_fault_comes_about_as_often_and_lasts_as_long_as_asked():
    random.seed(1)
    fault = Fault(every_s=1000, lasts_s=(50, 100))
    steps = [fault.active(1) for _ in range(500_000)]
    starts = sum(now and not before for before, now in zip(steps, steps[1:]))
    assert 400 < starts < 550            # 500,000 s / (1000 s between + 75 s each)
    assert 50 <= sum(steps) / starts <= 100
