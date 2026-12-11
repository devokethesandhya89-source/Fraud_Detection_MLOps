from fastapi.testclient import TestClient

from backend.app.main import app


def test_model_endpoint_explains_missing_model_without_fabricating_metrics():
    with TestClient(app) as client:
        response = client.get("/api/model")
    assert response.status_code == 200
    model = response.json()
    assert isinstance(model["loaded"], bool)
    if not model["loaded"]:
        assert model.get("metrics", {}) == {}