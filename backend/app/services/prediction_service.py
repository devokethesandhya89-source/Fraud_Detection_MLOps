from sqlalchemy.orm import Session

from backend.app.database.crud import create_transaction
from backend.app.ml.predictor import predict_one


def predict_and_store(db: Session, transaction: dict) -> dict:
    result = predict_one(transaction)
    record = create_transaction(db, transaction, result)
    return {"transaction_id": record.id, **result}