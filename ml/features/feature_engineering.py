import pandas as pd

NUMERIC_FEATURES = [
    "step",
    "amount",
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
    "errorBalanceOrig",
    "errorBalanceDest",
]
CATEGORICAL_FEATURES = ["type"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def build_features(frame: pd.DataFrame) -> pd.DataFrame:
    required = {
        "step",
        "type",
        "amount",
        "oldbalanceOrg",
        "newbalanceOrig",
        "oldbalanceDest",
        "newbalanceDest",
    }
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Transactions are missing feature fields: {sorted(missing)}")
    features = frame.loc[:, sorted(required)].copy()
    features["errorBalanceOrig"] = (
        features["oldbalanceOrg"] - features["amount"] - features["newbalanceOrig"]
    )
    features["errorBalanceDest"] = (
        features["oldbalanceDest"] + features["amount"] - features["newbalanceDest"]
    )
    return features.loc[:, FEATURES]