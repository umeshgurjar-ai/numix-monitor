# Plant monitor

Shows live temperature and humidity for two chambers, and power for one energy meter. All data is simulated.

## How to run

You need Python 3.10 or newer.

```
pip install -r requirements.txt
```

```
streamlit run app.py
```

The dashboard opens at http://localhost:8501. The simulator starts by itself in the background.

To run it online without installing anything, deploy this repository on Streamlit Community Cloud with `app.py` as the main file.

## How to see an alarm

1. In the sidebar, set Chamber 1 to "Value too high". The status becomes Warning within a few seconds.
2. After about 1 minute it becomes Alarm, and one alert is added to the table.
3. Set it back to "Normal". The alert closes when the value is inside the limits again.
4. Set the energy meter to "Sensor stopped". After 30 seconds it shows "No data".

## Rules

| Reading | Limits |
|---|---|
| Temperature | 23 to 27 °C |
| Humidity | 55 to 65 % |
| Power | up to 50 kW |

- **OK**: the value is inside the limits.
- **Warning**: the value is outside the limits, but for less than 1 minute.
- **Alarm**: the value has stayed outside for 1 minute. One alert is saved.
- **No data**: no valid reading for more than 30 seconds.
- Impossible values (such as 999 °C) and text are rejected and saved in a separate table.

## Files

| File | What it does |
|---|---|
| `config.py` | Limits and timings. Change settings here. |
| `simulator.py` | Makes, checks and saves a reading every 5 seconds, and raises alerts |
| `database.py` | Reads and writes the SQLite database |
| `alarm.py` | The rules above |
| `app.py` | The Streamlit dashboard |
| `test_monitor.py` | Tests. Run with `python -m pytest` |

## What is incomplete

- No real sensors. In a plant, `next_value()` in `simulator.py` would be replaced by a Modbus reading.
- Alerts appear on the dashboard and in the server log only. No email, SMS or WhatsApp.
- No login.
- Old readings are never deleted while the app runs. On Streamlit Cloud, history is lost when the app restarts.
- If a sensor stops during an alarm, the alert stays open until a good reading arrives.

## AI tools used

I used Claude to help write this code.
