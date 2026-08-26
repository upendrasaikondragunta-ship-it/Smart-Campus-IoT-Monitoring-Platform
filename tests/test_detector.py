from app.detector import DEFAULT_THRESHOLDS, evaluate_reading


def base_reading():
    return {"temperature": 25, "humidity": 50, "air_quality": 80, "noise": 50}


def test_normal_reading():
    result = evaluate_reading(base_reading())
    assert result["status"] == "NORMAL"
    assert result["severity"] == "NONE"


def test_temperature_alert():
    reading = base_reading(); reading["temperature"] = 36
    result = evaluate_reading(reading)
    assert result["status"] == "ALERT"
    assert result["severity"] == "MEDIUM"
    assert "temperature above safe range" in result["alerts"]


def test_multiple_alerts():
    reading = base_reading(); reading["air_quality"] = 180; reading["noise"] = 90
    result = evaluate_reading(reading)
    assert result["status"] == "ALERT"
    assert result["severity"] == "HIGH"
    assert len(result["alerts"]) == 2


def test_custom_threshold():
    thresholds = dict(DEFAULT_THRESHOLDS)
    thresholds["temperature"] = {"min": 10, "max": 28}
    result = evaluate_reading(base_reading(), thresholds)
    assert result["status"] == "NORMAL"  # 25 remains within the configured range
