from pydantic import BaseModel


class AnalyticsSummary(BaseModel):
    total_predictions: int
    flagged_predictions: int
    flagged_rate: float
    average_probability: float
    risk_distribution: dict[str, int]
    available: bool