"""All settings live here. To change a limit, change only this file."""

DB_FILE = "monitor.db"
TIME_ZONE = "Asia/Kolkata"  # cloud servers use UTC, so we convert
READ_EVERY = 5          # seconds between two readings
ALERT_AFTER = 60        # seconds out of limits before one alert is raised
NO_DATA_AFTER = 30      # seconds of silence before we show "No data"

# low / high      : allowed limits (outside = problem)
# min / max       : what a real sensor can send (outside = bad reading, rejected)
# normal / fault  : values the simulator aims for
# noise           : how much the simulated value moves
METRICS = {
    "temperature": {"unit": "°C", "low": 23, "high": 27, "min": -20, "max": 80,
                    "normal": 25, "fault": 31, "noise": 0.15},
    "humidity":    {"unit": "%",  "low": 55, "high": 65, "min": 0, "max": 100,
                    "normal": 60, "fault": 75, "noise": 0.5},
    "power":       {"unit": "kW", "low": 0,  "high": 50, "min": 0, "max": 500,
                    "normal": 38, "fault": 62, "noise": 1.0},
}

SENSORS = {
    "Chamber 1": ["temperature", "humidity"],
    "Chamber 2": ["temperature", "humidity"],
    "Energy meter": ["power"],
}
