"""Web dashboard. Start it with: streamlit run app.py"""
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

import alarm
import config
import database as db
import simulator

COLOURS = {"OK": "green", "Warning": "orange", "Alarm": "red", "No data": "gray"}
MODES = {"normal": "Normal", "high": "Value too high", "stopped": "Sensor stopped", "bad": "Bad readings"}

st.set_page_config(page_title="Plant monitor", page_icon="🏭", layout="wide")


@st.cache_resource      # start once, not on every page refresh
def start_simulator(settings):
    return simulator.start()


# If a setting in config.py changes, the text changes and a fresh simulator starts.
start_simulator(repr((config.METRICS, config.SENSORS, config.READ_EVERY,
                      config.ALERT_AFTER, config.NO_DATA_AFTER)))


def local_time(t):
    return datetime.fromtimestamp(t, ZoneInfo(config.TIME_ZONE)).replace(tzinfo=None)


def clock(t):
    return local_time(t).strftime("%H:%M:%S") if t else "Still active"


def show_metric(sensor, metric, now):
    m = config.METRICS[metric]
    readings = db.get_readings(sensor, metric, now - 600)
    status = alarm.get_status(metric, readings, now)
    last = db.last_reading(sensor, metric)

    st.markdown(f"**{metric.capitalize()}** :{COLOURS[status]}-background[**{status}**]")
    if status == "No data":
        st.metric("Now", "No data", label_visibility="collapsed")
        st.caption(f"Last reading: {clock(last[0]) if last else 'never'}")
    else:
        st.metric("Now", f"{last[1]:.1f} {m['unit']}", label_visibility="collapsed")
        st.caption(f"Limits: {m['low']} to {m['high']} {m['unit']}")
    if readings:
        chart = pd.DataFrame(readings, columns=["time", "value"])
        chart["time"] = chart["time"].map(local_time)
        chart["low limit"], chart["high limit"] = m["low"], m["high"]
        st.line_chart(chart, x="time", y=["value", "low limit", "high limit"],
                      color=["#1f77b4", "#d9534f", "#d9534f"], height=200)


@st.fragment(run_every=config.READ_EVERY)      # refresh this part every few seconds
def live_view():
    now = time.time()
    active = db.run("SELECT sensor, metric FROM alerts WHERE ended IS NULL")
    if active:
        st.error("ALARM: " + ", ".join(f"{s} {m}" for s, m in active), icon="🚨")
    for column, (sensor, metrics) in zip(st.columns(len(config.SENSORS)), config.SENSORS.items()):
        with column.container(border=True):
            st.subheader(sensor)
            for metric in metrics:
                show_metric(sensor, metric, now)

    st.subheader("Alerts")
    rows = db.run("SELECT started, ended, sensor, metric, value FROM alerts ORDER BY id DESC LIMIT 20")
    if rows:
        table = pd.DataFrame(rows, columns=["Started", "Ended", "Sensor", "Metric", "Value"])
        table["Started"] = table["Started"].map(clock)
        table["Ended"] = [clock(r[1]) for r in rows]
        st.dataframe(table, hide_index=True)
    else:
        st.write("No alerts yet.")
    st.caption(f"Rejected bad readings: {db.run('SELECT COUNT(*) FROM rejected')[0][0]}")


st.title("Plant monitor")
st.caption("Simulated data. No real machines are connected.")
with st.sidebar:
    st.header("Demo controls")
    for name in config.SENSORS:
        options = list(MODES)
        choice = st.selectbox(name, options, index=options.index(db.get_mode(name)), format_func=MODES.get)
        if choice != db.get_mode(name):
            db.set_mode(name, choice)
live_view()
