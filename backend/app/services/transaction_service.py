import json

from sqlalchemy.orm import Session

from backend.app.database.crud import list_transactions, transaction_count


def get_transaction_history(
    db: Session,
    limit: int = 50,
    offset: int = 0,
    prediction: int | None = None,
) -> dict:
    items = list_transactions(db, limit, offset, prediction)
    return {
        "items": [
            {
                "id": row.id,
                "request_data": json.loads(row.request_data),
                "prediction": row.prediction,
                "probability": row.probability,
                "risk_level": row.risk_level,
                "threshold": row.threshold,
                "model_version": row.model_version,
                "created_at": row.created_at,
            }
            for row in items
        ],
        "total": transaction_count(db, prediction),
        "limit": limit,
        "offset": offset,
    }