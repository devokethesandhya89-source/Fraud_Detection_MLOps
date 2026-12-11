import pandas as pd
import pytest

from ml.data.validation import validate_transactions
from ml.features.feature_engineering import FEATURES, build_features
from ml.models.evaluate import evaluate_probabilities, optimize_threshold
from mlops.retraining.validation import validate_candidate


def sample_transactions():
    return pd.DataFrame(
        {
            "step": [1, 2],
            "type": ["PAYMENT", "TRANSFER"],
            "amount": [10.0, 20.0],
            "oldbalanceOrg": [100.0, 50.0],
            "newbalanceOrig": [90.0, 30.0],
            "oldbalanceDest": [0.0, 0.0],
            "newbalanceDest": [10.0, 20.0],
            "isFraud": [0, 1],
        }
    )


def test_feature_builder_creates_expected_features():
    frame = validate_transactions(sample_transactions())
    features = build_features(frame)
    assert list(features.columns) == FEATURES
    assert features.loc[0, "errorBalanceOrig"] == 0
    assert features.loc[1, "errorBalanceDest"] == 0


def test_validation_rejects_non_binary_target():
    frame = sample_transactions()
    frame["isFraud"] = [0, 2]
    with pytest.raises(ValueError, match="binary"):
        validate_transactions(frame)


def test_threshold_is_selected_using_validation_probabilities():
    y_true = pd.Series([0, 0, 1, 1])
    probabilities = pd.Series([0.05, 0.3, 0.65, 0.9])
    threshold = optimize_threshold(y_true, probabilities)
    report = evaluate_probabilities(y_true, probabilities, threshold)
    assert 0 < threshold < 1
    assert report["recall"] == 1.0
    assert len(report["confusion_matrix"]) == 2


def test_candidate_validation_checks_promotion_metrics():
    assert validate_candidate(
        {"pr_auc": 0.2, "precision": 0.1, "recall": 0.8, "f1": 0.15, "roc_auc": 0.9}
    )
    assert not validate_candidate(
        {"pr_auc": 0.2, "precision": 0.1, "recall": 0.2, "f1": 0.15, "roc_auc": 0.9}
    )