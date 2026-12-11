import json
from pathlib import Path

import pandas as pd
import yaml
from sqlalchemy.orm import Session

from backend.app.database.models import Transaction
from ml.data.ingestion import PROJECT_ROOT
from mlops.monitoring.data_drift import compare_numeric_features
from mlops.monitoring.prediction_drift import prediction_drift_summary

MONITORING_CONFIG = PROJECT_ROOT / "configs" / "monitoring.yaml"


def monitoring_report(db: Session) -> dict:
    with MONITORING_CONFIG.open(encoding="utf-8") as file:
        config = yaml.safe_load(file)
    prediction_config = config["prediction_drift"]
    data_config = config["data_drift"]
    recent_window = int(prediction_config["comparison_window"])
    baseline_window = int(prediction_config["baseline_window"])
    recent_rows = (
        db.query(Transaction)
        .order_by(Transaction.created_at.desc())
        .limit(recent_window)
        .all()
    )
    previous_rows = (
        db.query(Transaction)
        .order_by(Transaction.created_at.desc())
        .offset(recent_window)
        .limit(baseline_window)
        .all()
    )
    recent = [json.loads(row.request_data) for row in recent_rows]
    prediction_report = prediction_drift_summary(
        [row.prediction for row in recent_rows],
        [row.prediction for row in previous_rows],
        float(prediction_config["absolute_rate_change"]),
    )
    reference_file = PROJECT_ROOT / data_config["reference_path"]
    drift = {"available": False, "reason": "Reference sample data/reference/reference.csv is missing."}
    if reference_file.is_file() and recent:
        reference = pd.read_csv(reference_file)
        drift = {
            "available": True,
            "sample_size": len(recent),
            "features": compare_numeric_features(
                reference,
                pd.DataFrame(recent),
                float(data_config["psi_watch"]),
                float(data_config["psi_drift"]),
            ),
        }
    return {
        "prediction_drift": prediction_report,
        "data_drift": drift,
        "recent_predictions": len(recent_rows),
    }