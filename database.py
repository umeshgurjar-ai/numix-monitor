"""Everything that reads from or writes to the SQLite database."""
import sqlite3
from contextlib import closing

import config

TABLES = """
CREATE TABLE IF NOT EXISTS readings (time REAL, sensor TEXT, metric TEXT, value REAL);
CREATE INDEX IF NOT EXISTS idx_readings ON readings (sensor, metric, time);
CREATE TABLE IF NOT EXISTS rejected (time REAL, sensor TEXT, metric TEXT, value TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS alerts (id INTEGER PRIMARY KEY, started REAL, ended REAL,
                                   sensor TEXT, metric TEXT, value REAL);
CREATE TABLE IF NOT EXISTS demo_mode (sensor TEXT PRIMARY KEY, mode TEXT);
CREATE TABLE IF NOT EXISTS owner (id INTEGER PRIMARY KEY, name TEXT);
"""


def run(sql, values=()):
    """Run one SQL command, save it, and return the rows (if any)."""
    with closing(sqlite3.connect(config.DB_FILE, timeout=10)) as con:
        rows = con.execute(sql, values).fetchall()
        con.commit()
        return rows


def setup():
    with closing(sqlite3.connect(config.DB_FILE, timeout=10)) as con:
        con.execute("PRAGMA journal_mode=WAL")  # dashboard can read while simulator writes
        con.executescript(TABLES)


def save_reading(time, sensor, metric, value):
    run("INSERT INTO readings VALUES (?,?,?,?)", (time, sensor, metric, value))


def save_rejected(time, sensor, metric, value, reason):
    run("INSERT INTO rejected VALUES (?,?,?,?,?)", (time, sensor, metric, str(value), reason))


def get_readings(sensor, metric, since):
    """Return [(time, value), ...], oldest first."""
    return run("SELECT time, value FROM readings WHERE sensor=? AND metric=? AND time>=? ORDER BY time",
               (sensor, metric, since))


def last_reading(sensor, metric):
    rows = run("SELECT time, value FROM readings WHERE sensor=? AND metric=? ORDER BY time DESC LIMIT 1",
               (sensor, metric))
    return rows[0] if rows else None


def open_alert(sensor, metric):
    """Return the id of the alert that is still active, or None."""
    rows = run("SELECT id FROM alerts WHERE sensor=? AND metric=? AND ended IS NULL", (sensor, metric))
    return rows[0][0] if rows else None


def start_alert(time, sensor, metric, value):
    run("INSERT INTO alerts (started, sensor, metric, value) VALUES (?,?,?,?)", (time, sensor, metric, value))


def end_alert(alert_id, time):
    run("UPDATE alerts SET ended=? WHERE id=?", (time, alert_id))


def set_mode(sensor, mode):
    run("INSERT OR REPLACE INTO demo_mode VALUES (?,?)", (sensor, mode))


def get_mode(sensor):
    rows = run("SELECT mode FROM demo_mode WHERE sensor=?", (sensor,))
    return rows[0][0] if rows else "normal"


def set_owner(name):
    """Remember which simulator is in charge, so that two never run together."""
    run("INSERT OR REPLACE INTO owner VALUES (1,?)", (name,))


def get_owner():
    rows = run("SELECT name FROM owner WHERE id=1")
    return rows[0][0] if rows else None
