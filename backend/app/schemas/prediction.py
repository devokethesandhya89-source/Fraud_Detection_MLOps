from pydantic import BaseModel, ConfigDict, Field


class TransactionInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    step: int = Field(ge=0)
    type: str = Field(min_length=1, max_length=20)
    amount: float = Field(ge=0, allow_inf_nan=False)
    nameOrig: str = Field(default="", max_length=64)
    oldbalanceOrg: float = Field(ge=0, allow_inf_nan=False)
    newbalanceOrig: float = Field(ge=0, allow_inf_nan=False)
    nameDest: str = Field(default="", max_length=64)
    oldbalanceDest: float = Field(ge=0, allow_inf_nan=False)
    newbalanceDest: float = Field(ge=0, allow_inf_nan=False)


class PredictionResponse(BaseModel):
    transaction_id: int
    probability: float
    prediction: int
    risk_level: str
    threshold: float
    model_version: str


class BatchPredictionRequest(BaseModel):
    transactions: list[TransactionInput] = Field(min_length=1)