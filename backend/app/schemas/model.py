from pydantic import BaseModel


class ModelInfo(BaseModel):
    loaded: bool
    model_version: str | None = None
    model_name: str | None = None
    threshold: float | None = None
    metrics: dict = {}