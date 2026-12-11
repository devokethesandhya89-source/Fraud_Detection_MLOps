from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.database.models import Transaction


def get_analytics(db: Session) -> dict:
    total = db.query(func.count(Transaction.id)).scalar() or 0
    flagged = (
        db.query(func.count(Transaction.id))
        .filter(Transaction.prediction == 1)
        .scalar()
        or 0
    )
    average = db.query(func.avg(Transaction.probability)).scalar()
    risk_distribution = dict(
        db.query(Transaction.risk_level, func.count(Transaction.id))
        .group_by(Transaction.risk_level)
        .all()
    )
    return {
        "total_predictions": total,
        "flagged_predictions": flagged,
        "flagged_rate": flagged / total if total else 0.0,
        "average_probability": float(average or 0.0),
        "risk_distribution": risk_distribution,
        "available": total > 0,
    }