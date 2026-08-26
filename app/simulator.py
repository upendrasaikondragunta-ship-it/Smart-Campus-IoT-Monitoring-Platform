"""Simulated IoT sensor producer used for local development/demo."""

import random

LOCATIONS = [
    ("SENSOR-01", "Computer Science Block"),
    ("SENSOR-02", "Library"),
    ("SENSOR-03", "Main Laboratory"),
]


def generate_reading(sensor_index=None):
    if sensor_index is None:
        sensor_id, location = random.choice(LOCATIONS)
    else:
        sensor_id, location = LOCATIONS[sensor_index % len(LOCATIONS)]

    return {
        "sensor_id": sensor_id,
        "location": location,
        "temperature": round(random.uniform(20, 35), 2),
        "humidity": round(random.uniform(30, 80), 2),
        "air_quality": round(random.uniform(40, 180), 2),
        "noise": round(random.uniform(35, 90), 2),
    }
