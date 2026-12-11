import numpy as np
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.ml import predictor
from backend.app.database.database import Base, get_db
from backend.app.main import app
from backend.app.services import prediction_service


class StubPipeline:
    def predict_proba(self, features):
        assert "errorBalanceOrig" in features
        return np.array([[0.1, 0.9]])


def test_predictor_returns_thresholded_probability(monkeypatch):
    monkeypatch.setattr(
        predictor,
        "get_model_bundle",
        lambda: {"pipeline": StubPipeline(), "threshold": 0.6, "model_version": "test"},
    )
    result = predictor.predict_one(
        {
            "step": 1,
            "type": "TRANSFER",
            "amount": 10,
            "oldbalanceOrg": 10,
            "newbalanceOrig": 0,
            "oldbalanceDest": 0,
            "newbalanceDest": 10,
        }
    )
    assert result["prediction"] == 1
    assert result["risk_level"] == "high"
    assert result["model_version"] == "test"


def test_prediction_endpoint_records_real_api_response(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_database():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr(
        prediction_service,
        "predict_one",
        lambda transaction: {
            "probability": 0.91,
            "prediction": 1,
            "risk_level": "high",
            "threshold": 0.6,
            "model_version": "test-model",
        },
    )
    app.dependency_overrides[get_db] = override_database
    request = {
        "step": 1,
        "type": "TRANSFER",
        "amount": 10,
        "oldbalanceOrg": 10,
        "newbalanceOrig": 0,
        "oldbalanceDest": 0,
        "newbalanceDest": 10,
    }
    try:
        with TestClient(app) as client:
            response = client.post("/api/predictions", json=request)
            history = client.get("/api/transactions").json()
        assert response.status_code == 200
        assert response.json()["probability"] == 0.91
        assert response.json()["prediction"] == 1
        assert history["total"] == 1
        assert history["items"][0]["request_data"]["amount"] == 10
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()