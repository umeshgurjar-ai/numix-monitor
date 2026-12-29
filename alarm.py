"""The rules: is a value OK, in Alarm, or is there no data?"""
import math

import config
import database as db


def check_reading(metric, value):
    """Return None if the reading is usable, otherwise the reason it is rejected."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return "not a number"
    m = config.METRICS[metric]
    if not m["min"] <= value <= m["max"]:
        return "impossible value"
    return None


def in_limits(metric, value):
    m = config.METRICS[metric]
    return m["low"] <= value <= m["high"]


def out_since(metric, readings):
    """When did the current out-of-limits period start? None if the last value is fine.

    Walk backwards from the newest reading. Stop at the first good value,
    or at a gap in the data, because we do not know what happened in a gap.
    """
    start = None
    for time, value in reversed(readings):
        if in_limits(metric, value):
            break
        if start is not None and start - time > config.NO_DATA_AFTER:
            break
        start = time
    return start


def get_status(metric, readings, now):
    """Return 'No data', 'OK', 'Warning' (just went out) or 'Alarm' (out for 1 minute)."""
    if not readings or now - readings[-1][0] > config.NO_DATA_AFTER:
        return "No data"
    start = out_since(metric, readings)
    if start is None:
        return "OK"
    return "Alarm" if readings[-1][0] - start >= config.ALERT_AFTER else "Warning"


def update_alert(sensor, metric, now):
    """Start one alert when the status becomes Alarm. Close it when the value is OK again."""
    readings = db.get_readings(sensor, metric, now - config.ALERT_AFTER * 5)
    status = get_status(metric, readings, now)
    active = db.open_alert(sensor, metric)
    if status == "Alarm" and active is None:
        db.start_alert(now, sensor, metric, readings[-1][1])
        return "started"
    if status == "OK" and active is not None:
        db.end_alert(active, now)
        return "ended"
    return None
