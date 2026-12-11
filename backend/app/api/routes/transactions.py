from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.database.database import get_db
from backend.app.services.transaction_service import get_transaction_history

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("")
def history(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    prediction: int | None = Query(None, ge=0, le=1),
    db: Session = Depends(get_db),
):
    return get_transaction_history(db, limit, offset, prediction)