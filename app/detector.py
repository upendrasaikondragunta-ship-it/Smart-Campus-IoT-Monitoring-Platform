"""Configurable rule-based anomaly detection for campus sensor readings."""

DEFAULT_THRESHOLDS = {
    "temperature": {"min": 18.0, "max": 32.0},
    "humidity": {"min": 25.0, "max": 75.0},
    "air_quality": {"min": 0.0, "max": 150.0},
    "noise": {"min": 0.0, "max": 75.0},
}


def evaluate_reading(reading: dict, thresholds=None) -> dict:
    """Evaluate a reading using configurable safe ranges."""
    thresholds = thresholds or DEFAULT_THRESHOLDS
    alerts = []
    severities = []

    for metric, limits in thresholds.items():
        value = reading.get(metric)
        if value is None:
            continue
        if value < limits["min"]:
            alerts.append(f"{metric} below safe range")
            severities.append("HIGH" if metric in {"air_quality", "noise"} else "MEDIUM")
        elif value > limits["max"]:
            alerts.append(f"{metric} above safe range")
            severities.append("HIGH" if metric in {"air_quality", "noise"} else "MEDIUM")

    severity = "HIGH" if "HIGH" in severities else ("MEDIUM" if severities else "NONE")
    return {"status": "ALERT" if alerts else "NORMAL", "alerts": alerts, "severity": severity}
