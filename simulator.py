"""Makes fake sensor readings, checks them, saves them and raises alerts.

The dashboard starts this in the background, so there is only one program to run.

In a real plant, only next_value() would change: it would read a Modbus gateway instead.
"""
import random
import threading
import time
import uuid

import alarm
import config
import database as db


def next_value(metric, old, mode):
    """Move the old value a little towards its target, plus some random noise."""
    if mode == "bad":
        return random.choice([999, "ERR"])
    m = config.METRICS[metric]
    target = m["fault"] if mode == "high" else m["normal"]
    return round(old + 0.2 * (target - old) + random.gauss(0, m["noise"]), 2)


def one_round(values, now):
    """Take one reading from every sensor."""
    for sensor, metrics in config.SENSORS.items():
        mode = db.get_mode(sensor)
        if mode == "stopped":       # sensor is silent: save nothing
            continue
        for metric in metrics:
            value = next_value(metric, values[sensor, metric], mode)
            reason = alarm.check_reading(metric, value)
            if reason:
                db.save_rejected(now, sensor, metric, value, reason)
                continue
            values[sensor, metric] = value
            db.save_reading(now, sensor, metric, value)
            event = alarm.update_alert(sensor, metric, now)
            if event:
                print(f"ALERT {event}: {sensor} {metric} = {value}", flush=True)


def loop(my_id):
    """Take readings until a newer simulator takes over."""
    values = {(s, m): config.METRICS[m]["normal"] for s, ms in config.SENSORS.items() for m in ms}
    while db.get_owner() == my_id:
        try:
            one_round(values, time.time())
        except Exception as error:      # one failed round must not stop the monitor
            print(f"Simulator error: {error}", flush=True)
        time.sleep(config.READ_EVERY)


def start():
    """Start the simulator in a background thread."""
    db.setup()
    for sensor in config.SENSORS:
        db.set_mode(sensor, "normal")
    my_id = uuid.uuid4().hex
    db.set_owner(my_id)                 # any older simulator now stops by itself
    threading.Thread(target=loop, args=(my_id,), daemon=True).start()
    return my_id
