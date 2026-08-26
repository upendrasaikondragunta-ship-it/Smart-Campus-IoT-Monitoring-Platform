from app import create_app


def test_post_reading(tmp_path, monkeypatch):
    import app.db as db
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    client = create_app(testing=True).test_client()
    payload = {"sensor_id":"TEST-01","location":"Library","temperature":25,"humidity":50,"air_quality":80,"noise":50}
    response = client.post("/api/readings", json=payload)
    assert response.status_code == 201
    assert response.get_json()["status"] == "NORMAL"
    assert response.get_json()["severity"] == "NONE"


def test_missing_fields():
    client = create_app(testing=True).test_client()
    response = client.post("/api/readings", json={"sensor_id":"TEST-01"})
    assert response.status_code == 400


def test_dashboard_route():
    client = create_app(testing=True).test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert b"Smart Campus Monitoring Platform" in response.data


def test_threshold_and_alert_history(tmp_path, monkeypatch):
    import app.db as db
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    client = create_app(testing=True).test_client()
    response = client.put("/api/thresholds/temperature", json={"min": 18, "max": 30})
    assert response.status_code == 200
    response = client.post("/api/readings", json={"sensor_id":"TEST-ALERT","location":"Lab","temperature":35,"humidity":50,"air_quality":80,"noise":50})
    assert response.status_code == 201
    assert response.get_json()["severity"] == "MEDIUM"
    alerts = client.get("/api/alerts").get_json()
    assert alerts[0]["sensor_id"] == "TEST-ALERT"


def test_sensor_state_endpoint(tmp_path, monkeypatch):
    import app.db as db
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    client = create_app(testing=True).test_client()
    client.post("/api/readings", json={"sensor_id":"TEST-STATE","location":"Block A","temperature":25,"humidity":50,"air_quality":80,"noise":50})
    states = client.get("/api/sensors/states").get_json()
    assert states[0]["sensor_state"] == "ONLINE"
