from fastapi.testclient import TestClient

from backend.app.main import app


def test_health_and_analytics_endpoints_are_real_and_responsive():
    with TestClient(app) as client:
        health = client.get("/health")
        analytics = client.get("/api/analytics")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert "model_ready" in health.json()
    assert analytics.status_code == 200
    assert {"total_predictions", "flagged_predictions", "available"} <= set(
        analytics.json()
    )


def test_prediction_input_is_validated_before_scoring():
    with TestClient(app) as client:
        response = client.post("/api/predictions", json={"amount": -5})
    assert response.status_code == 422


def test_monitoring_endpoint_reports_configured_drift_windows():
    with TestClient(app) as client:
        response = client.get("/api/monitoring")
    assert response.status_code == 200
    report = response.json()
    assert "prediction_drift" in report
    assert "data_drift" in report
    assert report["recent_predictions"] >= 0