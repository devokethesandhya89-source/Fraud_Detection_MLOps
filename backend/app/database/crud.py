import json

from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.app.database.models import Transaction


def create_transaction(db: Session, request_data: dict, result: dict) -> Transaction:
    row = Transaction(
        request_data=json.dumps(request_data),
        prediction=result["prediction"],
        probability=result["probability"],
        risk_level=result["risk_level"],
        threshold=result["threshold"],
        model_version=result["model_version"],
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_transactions(
    db: Session, limit: int = 100, offset: int = 0, prediction: int | None = None
) -> list[Transaction]:
    query = db.query(Transaction)
    if prediction is not None:
        query = query.filter(Transaction.prediction == prediction)
    return query.order_by(desc(Transaction.created_at)).offset(offset).limit(limit).all()


def transaction_count(db: Session, prediction: int | None = None) -> int:
    query = db.query(Transaction)
    if prediction is not None:
        query = query.filter(Transaction.prediction == prediction)
    return query.count()