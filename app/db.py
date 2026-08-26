import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "campus.db"

DEFAULT_THRESHOLDS = {
    "temperature": (18.0, 32.0),
    "humidity": (25.0, 75.0),
    "air_quality": (0.0, 150.0),
    "noise": (0.0, 75.0),
}


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _column_names(conn, table):
    return {
        row[1]
        for row in conn.execute(
            f"PRAGMA table_info({table})"
        ).fetchall()
    }


def init_db():
    conn = get_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sensor_id TEXT NOT NULL,
            location TEXT NOT NULL,
            temperature REAL NOT NULL,
            humidity REAL NOT NULL,
            air_quality REAL NOT NULL,
            noise REAL NOT NULL,
            status TEXT NOT NULL,
            alerts TEXT NOT NULL,
            severity TEXT NOT NULL DEFAULT 'NONE',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cols = _column_names(conn, "readings")

    if "severity" not in cols:
        conn.execute(
            "ALTER TABLE readings "
            "ADD COLUMN severity TEXT NOT NULL DEFAULT 'NONE'"
        )

    conn.execute("""
        CREATE TABLE IF NOT EXISTS thresholds (
            metric TEXT PRIMARY KEY,
            min_value REAL NOT NULL,
            max_value REAL NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sensor_id TEXT NOT NULL,
            location TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            severity TEXT NOT NULL,
            value REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS sensor_states (
            sensor_id TEXT PRIMARY KEY,
            location TEXT NOT NULL,
            state TEXT NOT NULL,
            last_seen TIMESTAMP NOT NULL
        )
    """)

    for metric, (low, high) in DEFAULT_THRESHOLDS.items():
        conn.execute("""
            INSERT OR IGNORE INTO thresholds(
                metric,
                min_value,
                max_value
            )
            VALUES (?, ?, ?)
        """, (metric, low, high))

    conn.commit()
    conn.close()


def get_thresholds():
    conn = get_connection()

    rows = conn.execute("""
        SELECT metric, min_value, max_value
        FROM thresholds
        ORDER BY metric
    """).fetchall()

    conn.close()

    return {
        row["metric"]: {
            "min": row["min_value"],
            "max": row["max_value"],
        }
        for row in rows
    }


def update_threshold(metric, min_value, max_value):
    if metric not in DEFAULT_THRESHOLDS:
        raise ValueError("Unsupported metric")

    if min_value >= max_value:
        raise ValueError("Minimum must be less than maximum")

    conn = get_connection()

    conn.execute("""
        INSERT INTO thresholds(
            metric,
            min_value,
            max_value,
            updated_at
        )
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)

        ON CONFLICT(metric) DO UPDATE SET
            min_value=excluded.min_value,
            max_value=excluded.max_value,
            updated_at=CURRENT_TIMESTAMP
    """, (metric, min_value, max_value))

    conn.commit()
    conn.close()


def insert_reading(reading):
    conn = get_connection()

    alerts = reading.get("alerts", [])
    status = reading.get("status", "NORMAL")
    severity = reading.get("severity", "NONE")

    # Store the reading
    cur = conn.execute("""
        INSERT INTO readings
        (
            sensor_id,
            location,
            temperature,
            humidity,
            air_quality,
            noise,
            status,
            alerts,
            severity
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        reading["sensor_id"],
        reading["location"],
        reading["temperature"],
        reading["humidity"],
        reading["air_quality"],
        reading["noise"],
        status,
        ", ".join(alerts),
        severity,
    ))

    # -------------------------------------------------
    # ALERT HISTORY
    # -------------------------------------------------
    #
    # The C processor uses WARNING.
    # The older Python detector used ALERT.
    #
    # Support both so the existing application remains
    # compatible.
    #
    if status in ("ALERT", "WARNING"):

        for alert in alerts:

            # Our C bridge may generate a generic message.
            # Determine the metric when possible.
            metric = None

            for possible_metric in (
                "temperature",
                "humidity",
                "air_quality",
                "noise",
            ):
                if possible_metric in alert.lower():
                    metric = possible_metric
                    break

            value = reading.get(metric) if metric else None

            conn.execute("""
                INSERT INTO alerts(
                    sensor_id,
                    location,
                    alert_type,
                    severity,
                    value
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                reading["sensor_id"],
                reading["location"],
                alert,
                severity,
                value,
            ))

    # -------------------------------------------------
    # SENSOR STATE
    # -------------------------------------------------

    state = (
        "WARNING"
        if status in ("ALERT", "WARNING")
        else "ONLINE"
    )

    conn.execute("""
        INSERT INTO sensor_states(
            sensor_id,
            location,
            state,
            last_seen
        )
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)

        ON CONFLICT(sensor_id) DO UPDATE SET
            location=excluded.location,
            state=excluded.state,
            last_seen=CURRENT_TIMESTAMP
    """, (
        reading["sensor_id"],
        reading["location"],
        state,
    ))

    conn.commit()

    reading_id = cur.lastrowid

    conn.close()

    return reading_id


def _apply_sensor_state(row):
    data = dict(row)

    last_seen = (
        data.get("last_seen")
        or data.get("created_at")
    )

    try:
        seen = datetime.fromisoformat(
            str(last_seen).replace("Z", "+00:00")
        ).replace(tzinfo=None)

        age_seconds = (
            datetime.now(timezone.utc)
            .replace(tzinfo=None)
            - seen
        ).total_seconds()

    except (TypeError, ValueError):
        age_seconds = 0

    if age_seconds > 60:
        data["sensor_state"] = "OFFLINE"

    elif data.get("status") in ("ALERT", "WARNING"):
        data["sensor_state"] = "WARNING"

    else:
        data["sensor_state"] = "ONLINE"

    return data


def latest_readings(limit=20):
    conn = get_connection()

    rows = conn.execute("""
        SELECT
            r.*,
            s.state AS sensor_state,
            s.last_seen
        FROM readings r
        LEFT JOIN sensor_states s
            ON r.sensor_id = s.sensor_id
        ORDER BY r.id DESC
        LIMIT ?
    """, (limit,)).fetchall()

    conn.close()

    return [
        _apply_sensor_state(row)
        for row in rows
    ]


def alert_history(limit=20):
    conn = get_connection()

    rows = conn.execute("""
        SELECT *
        FROM alerts
        ORDER BY id DESC
        LIMIT ?
    """, (limit,)).fetchall()

    conn.close()

    return [
        dict(row)
        for row in rows
    ]


def sensor_states():
    conn = get_connection()

    rows = conn.execute("""
        SELECT *
        FROM sensor_states
        ORDER BY sensor_id
    """).fetchall()

    conn.close()

    return [
        _apply_sensor_state(row)
        for row in rows
    ]