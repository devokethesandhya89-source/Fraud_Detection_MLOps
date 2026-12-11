import math

import pandas as pd

from backend.app.ml.model_loader import get_model_bundle
from backend.app.utils.exceptions import ModelUnavailableError
from ml.features.feature_engineering import build_features


def predict_one(transaction: dict) -> dict:
    bundle = get_model_bundle()
    if bundle is None:
        raise ModelUnavailableError("A trained production model is not available.")
    features = build_features(pd.DataFrame([transaction]))
    probability = float(bundle["pipeline"].predict_proba(features)[0, 1])
    if not math.isfinite(probability):
        raise RuntimeError("The model returned a non-finite fraud probability.")
    threshold = float(bundle["threshold"])
    risk_level = (
        "high"
        if probability >= threshold
        else "medium"
        if probability >= threshold * 0.5
        else "low"
    )
    return {
        "probability": probability,
        "prediction": int(probability >= threshold),
        "risk_level": risk_level,
        "threshold": threshold,
        "model_version": bundle["model_version"],
    }