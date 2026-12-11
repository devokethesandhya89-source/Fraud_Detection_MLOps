import json
from pathlib import Path

import joblib

from backend.app.config.settings import MODEL_PATH

_bundle = None
_error: str | None = None


def get_model_bundle() -> dict | None:
    global _bundle, _error
    if _bundle is not None:
        return _bundle
    if not MODEL_PATH.is_file():
        _error = f"Model artifact not found: {MODEL_PATH}"
        return None
    try:
        loaded = joblib.load(MODEL_PATH)
        if not isinstance(loaded, dict) or not {
            "pipeline",
            "threshold",
            "model_version",
        }.issubset(loaded):
            raise ValueError("Model artifact does not contain the required bundle fields.")
        _bundle = loaded
        _error = None
        return _bundle
    except (OSError, ValueError, EOFError, KeyError) as error:
        _error = f"Could not load model artifact: {error}"
        raise RuntimeError(_error) from error


def reload_model() -> dict | None:
    global _bundle, _error
    _bundle, _error = None, None
    return get_model_bundle()


def model_error() -> str | None:
    return _error


def model_metadata() -> dict:
    if not MODEL_PATH.is_file():
        return {"loaded": False, "model_path": str(MODEL_PATH), "error": model_error()}
    bundle = get_model_bundle()
    if bundle is None:
        return {"loaded": False, "model_path": str(MODEL_PATH), "error": model_error()}
    metadata_path = MODEL_PATH.parent / "metrics.json"
    metrics = json.loads(metadata_path.read_text()) if metadata_path.is_file() else {}
    return {
        "loaded": True,
        "model_version": bundle["model_version"],
        "model_name": bundle.get("model_name", "unknown"),
        "threshold": bundle["threshold"],
        "metrics": metrics.get("test", {}),
        "model_path": str(MODEL_PATH),
    }