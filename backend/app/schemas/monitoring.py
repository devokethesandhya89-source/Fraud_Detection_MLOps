from pydantic import BaseModel


class MonitoringReport(BaseModel):
    prediction_drift: dict
    data_drift: dict
    recent_predictions: int