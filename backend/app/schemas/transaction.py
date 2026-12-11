from datetime import datetime

from pydantic import BaseModel


class TransactionRecord(BaseModel):
    id: int
    request_data: dict
    prediction: int
    probability: float
    risk_level: str
    threshold: float
    model_version: str
    created_at: datetime


class TransactionPage(BaseModel):
    items: list[TransactionRecord]
    total: int
    limit: int
    offset: int