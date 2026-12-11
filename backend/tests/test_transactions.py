from mlops.monitoring.data_drift import population_stability_index
from mlops.monitoring.prediction_drift import prediction_drift_summary


def test_prediction_drift_compares_recent_predictions_to_actual_baseline():
    report = prediction_drift_summary([0, 1, 1, 1], [0, 0, 0, 0])
    assert report["status"] == "drift"
    assert report["rate_delta"] == 0.75


def test_psi_is_non_negative_and_identical_samples_are_stable():
    baseline = [1, 2, 3, 4, 5]
    assert population_stability_index(baseline, baseline) == 0