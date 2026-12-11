from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.config.settings import MAX_BATCH_SIZE
from backend.app.database.database import get_db
from backend.app.schemas.prediction import (
    BatchPredictionRequest,
    PredictionResponse,
    TransactionInput,
)
from backend.app.services.prediction_service import predict_and_store

router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.post("", response_model=PredictionResponse)
def predict(payload: TransactionInput, db: Session = Depends(get_db)):
    try:
        return predict_and_store(db, payload.model_dump())
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@router.post("/batch")
def predict_batch(payload: BatchPredictionRequest, db: Session = Depends(get_db)):
    if len(payload.transactions) > MAX_BATCH_SIZE:
        raise HTTPException(
            status_code=413, detail=f"Batch size cannot exceed {MAX_BATCH_SIZE}."
        )
    try:
        return {
            "items": [
                predict_and_store(db, transaction.model_dump())
                for transaction in payload.transactions
            ]
        }
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error