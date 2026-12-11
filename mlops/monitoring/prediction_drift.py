def prediction_drift_summary(
    predictions: list[int],
    previous_predictions: list[int] | None = None,
    absolute_rate_change: float = 0.1,
) -> dict:
    count = len(predictions)
    fraud_rate = sum(predictions) / count if count else None
    previous_rate = (
        sum(previous_predictions) / len(previous_predictions)
        if previous_predictions
        else None
    )
    rate_delta = (
        fraud_rate - previous_rate
        if fraud_rate is not None and previous_rate is not None
        else None
    )
    return {
        "sample_size": count,
        "predicted_fraud": sum(predictions),
        "predicted_fraud_rate": fraud_rate,
        "baseline_sample_size": len(previous_predictions or []),
        "baseline_fraud_rate": previous_rate,
        "rate_delta": rate_delta,
        "status": (
            "insufficient_data"
            if count == 0
            else "drift"
            if rate_delta is not None and abs(rate_delta) >= absolute_rate_change
            else "available"
            if rate_delta is not None
            else "baseline_pending"
        ),
    }