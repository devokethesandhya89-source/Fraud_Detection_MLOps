import pandas as pd

from ml.data.ingestion import REQUIRED_COLUMNS


def validate_transactions(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        raise ValueError("The dataset contains no transactions.")
    missing = REQUIRED_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing)}")
    if frame["isFraud"].isna().any() or not set(frame["isFraud"].unique()).issubset(
        {0, 1}
    ):
        raise ValueError("isFraud must contain non-null binary values 0 and 1.")
    numeric_columns = [
        "step",
        "amount",
        "oldbalanceOrg",
        "newbalanceOrig",
        "oldbalanceDest",
        "newbalanceDest",
    ]
    for column in numeric_columns:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    if frame[numeric_columns].isna().any().any():
        raise ValueError("Numeric transaction fields contain missing or invalid values.")
    if (frame[numeric_columns] < 0).any().any():
        raise ValueError("Numeric transaction fields cannot be negative.")
    if frame["type"].isna().any():
        raise ValueError("Transaction type cannot be empty.")
    return frame