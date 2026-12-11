import logging
import os
import threading

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query

from backend.app.config.settings import ENABLE_RETRAINING, MODEL_PATH
from backend.app.ml.model_loader import model_metadata, reload_model
from backend.app.services.model_service import get_model_information, get_model_metrics
from ml.models.train import train_model

router = APIRouter(prefix="/model", tags=["model"])
LOGGER = logging.getLogger(__name__)
_retraining = {"status": "idle", "error": None, "model_version": None}
_lock = threading.Lock()


@router.get("")
def model_info():
    return get_model_information()


@router.get("/metrics")
def model_metrics():
    return get_model_metrics()


def _run_retraining(max_rows: int | None):
    with _lock:
        _retraining.update(status="running", error=None)
    try:
        report = train_model(max_rows=max_rows, promote=True)
        if report["promoted"]:
            reload_model()
        _retraining.update(
            status="completed" if report["promoted"] else "candidate_rejected",
            model_version=report["model_version"],
        )
    except Exception as error:
        LOGGER.exception("Controlled model retraining failed")
        _retraining.update(status="failed", error=str(error))


@router.post("/retrain", status_code=202)
def retrain(
    background_tasks: BackgroundTasks,
    max_rows: int = Query(300_000, ge=1_000),
):
    if not ENABLE_RETRAINING:
        raise HTTPException(
            status_code=403,
            detail="Retraining is disabled. Set ENABLE_RETRAINING=true to enable it.",
        )
    with _lock:
        if _retraining["status"] in {"queued", "running"}:
            raise HTTPException(status_code=409, detail="A retraining run is already in progress.")
        _retraining.update(status="queued", error=None)
        background_tasks.add_task(_run_retraining, max_rows)
    return {"status": "queued"}


@router.get("/retrain/status")
def retraining_status():
    return dict(_retraining)


@router.post("/rollback")
def rollback_model():
    if not ENABLE_RETRAINING:
        raise HTTPException(
            status_code=403,
            detail="Model changes are disabled. Set ENABLE_RETRAINING=true to enable rollback.",
        )
    model_path = MODEL_PATH
    previous_path = model_path.parent / "model.previous.joblib"
    if not model_path.is_file() or not previous_path.is_file():
        raise HTTPException(status_code=409, detail="No production rollback artifact is available.")
    if _retraining["status"] in {"queued", "running"}:
        raise HTTPException(status_code=409, detail="Rollback is unavailable during retraining.")
    current_metrics = model_path.parent / "metrics.json"
    previous_metrics = model_path.parent / "metrics.previous.json"
    temporary = model_path.parent / "model.rollback.tmp"
    os.replace(model_path, temporary)
    os.replace(previous_path, model_path)
    os.replace(temporary, previous_path)
    if current_metrics.is_file() and previous_metrics.is_file():
        temporary_metrics = model_path.parent / "metrics.rollback.tmp"
        os.replace(current_metrics, temporary_metrics)
        os.replace(previous_metrics, current_metrics)
        os.replace(temporary_metrics, previous_metrics)
    bundle = reload_model()
    return {
        "status": "rolled_back",
        "model_version": bundle["model_version"] if bundle else None,
    }