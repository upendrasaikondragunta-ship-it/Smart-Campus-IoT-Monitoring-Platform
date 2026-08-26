from flask import Flask, jsonify, render_template, request

from .db import (
    init_db,
    insert_reading,
    latest_readings,
    get_thresholds,
    update_threshold,
    alert_history,
    sensor_states,
)
from .detector import evaluate_reading
from .c_bridge import process_sensor_reading


def create_app(testing=False):
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )

    app.config["TESTING"] = testing

    init_db()

    @app.get("/")
    def dashboard():
        return render_template("index.html")

    @app.get("/api/readings")
    def get_readings():
        limit = min(
            max(request.args.get("limit", 20, type=int), 1),
            100,
        )
        return jsonify(latest_readings(limit))

    @app.post("/api/readings")
    def create_reading():
        data = request.get_json(silent=True) or {}

        required = [
            "sensor_id",
            "location",
            "temperature",
            "humidity",
            "air_quality",
            "noise",
        ]

        missing = [
            field for field in required
            if field not in data
        ]

        if missing:
            return jsonify({
                "error": "Missing fields",
                "fields": missing,
            }), 400

        try:
            reading = {
                "sensor_id": str(data["sensor_id"]),
                "location": str(data["location"]),
                "temperature": float(data["temperature"]),
                "humidity": float(data["humidity"]),
                "air_quality": float(data["air_quality"]),
                "noise": float(data["noise"]),
            }

        except (TypeError, ValueError):
            return jsonify({
                "error": "Sensor values must be numeric",
            }), 400

        # -------------------------------------------------
        # C SENSOR PROCESSING
        # -------------------------------------------------
        c_evaluation = process_sensor_reading(
            reading["sensor_id"],
            reading["temperature"],
            reading["humidity"],
            reading["air_quality"],
            reading["noise"],
        )

        reading["status"] = c_evaluation["status"]
        reading["alert_count"] = c_evaluation["alert_count"]

        # Database compatibility fields
        reading["alerts"] = []

        if reading["status"] == "WARNING":
            reading["alerts"].append(
                "Sensor threshold exceeded"
            )

        reading["severity"] = (
            "HIGH"
            if reading["alert_count"] >= 2
            else "MEDIUM"
            if reading["alert_count"] == 1
            else "NONE"
        )

        reading["id"] = insert_reading(reading)

        return jsonify(reading), 201

    @app.get("/api/alerts")
    def get_alerts():
        limit = min(
            max(request.args.get("limit", 20, type=int), 1),
            100,
        )
        return jsonify(alert_history(limit))

    @app.get("/api/thresholds")
    def get_threshold_config():
        return jsonify(get_thresholds())

    @app.put("/api/thresholds/<metric>")
    def set_threshold(metric):
        data = request.get_json(silent=True) or {}

        try:
            min_value = float(data["min"])
            max_value = float(data["max"])

            update_threshold(
                metric,
                min_value,
                max_value,
            )

        except (KeyError, TypeError, ValueError) as exc:
            return jsonify({
                "error": str(exc) or "Invalid threshold",
            }), 400

        return jsonify(get_thresholds()[metric])

    @app.get("/api/sensors/states")
    def get_sensor_states():
        return jsonify(sensor_states())

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)