from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database.database import get_db
from backend.app.services.monitoring_service import monitoring_report

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.get("")
def monitoring(db: Session = Depends(get_db)):
    return monitoring_report(db)