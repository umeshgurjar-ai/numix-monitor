"""Run with: python -m pytest"""
import time

import pytest

import alarm
import config
import database as db
import simulator


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_FILE", str(tmp_path / "test.db"))
    db.setup()


def series(value, seconds, start=0):
    return [(t, value) for t in range(start, start + seconds + 1, 5)]


def test_limits_are_inclusive():
    assert alarm.in_limits("temperature", 23) and alarm.in_limits("temperature", 27)
    assert not alarm.in_limits("temperature", 27.1)


@pytest.mark.parametrize("value", [999, "ERR", None, float("nan"), True])
def test_bad_readings_are_rejected(value):
    assert alarm.check_reading("temperature", value)


def test_alarm_only_after_one_minute():
    assert alarm.get_status("temperature", series(30, 55), 55) == "Warning"
    assert alarm.get_status("temperature", series(30, 60), 60) == "Alarm"


def test_one_good_value_restarts_the_minute():
    readings = series(30, 40) + [(45, 25)] + series(30, 40, start=50)
    assert alarm.get_status("temperature", readings, 90) == "Warning"


def test_no_data_after_30_seconds():
    assert alarm.get_status("power", series(40, 10), 40) == "OK"
    assert alarm.get_status("power", series(40, 10), 41) == "No data"
    assert alarm.get_status("power", [], 0) == "No data"


def test_a_long_gap_does_not_count_as_out_of_limits():
    readings = series(30, 20) + series(30, 20, start=100)
    assert alarm.get_status("temperature", readings, 120) == "Warning"


def test_only_one_alert_then_it_closes():
    events = []
    for t in range(0, 300, 5):
        db.save_reading(t, "Chamber 1", "temperature", 30)
        events.append(alarm.update_alert("Chamber 1", "temperature", t))
    db.save_reading(300, "Chamber 1", "temperature", 25)
    events.append(alarm.update_alert("Chamber 1", "temperature", 300))
    assert [e for e in events if e] == ["started", "ended"]
    assert db.run("SELECT COUNT(*) FROM alerts") == [(1,)]


def test_normal_simulation_stays_in_limits():
    values = {(s, m): config.METRICS[m]["normal"] for s, ms in config.SENSORS.items() for m in ms}
    for i in range(300):
        simulator.one_round(values, i * 5)
    assert db.run("SELECT COUNT(*) FROM readings") == [(1500,)]
    assert db.run("SELECT COUNT(*) FROM alerts") == [(0,)]


def test_new_simulator_stops_the_old_one(monkeypatch):
    monkeypatch.setattr(config, "READ_EVERY", 0.05)
    first = simulator.start()
    second = simulator.start()
    assert first != second and db.get_owner() == second
    simulator.loop(first)       # returns at once, because it is no longer in charge
    db.set_owner("nobody")      # stop the second one too
    time.sleep(0.3)
