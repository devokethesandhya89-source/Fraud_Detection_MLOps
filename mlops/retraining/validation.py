def validate_candidate(
    metrics: dict,
    minimum_pr_auc: float = 0.01,
    minimum_recall: float = 0.5,
    baseline_metrics: dict | None = None,
) -> bool:
    required = {"pr_auc", "precision", "recall", "f1", "roc_auc"}
    if not required.issubset(metrics):
        return False
    values = [metrics[key] for key in required]
    valid = (
        all(isinstance(value, (int, float)) and 0 <= value <= 1 for value in values)
        and metrics["pr_auc"] >= minimum_pr_auc
        and metrics["recall"] >= minimum_recall
    )
    if not valid or baseline_metrics is None:
        return valid
    if not required.issubset(baseline_metrics):
        return False
    baseline_values = [baseline_metrics[key] for key in required]
    if not all(
        isinstance(value, (int, float)) and 0 <= value <= 1
        for value in baseline_values
    ):
        return False
    return (
        metrics["pr_auc"] >= baseline_metrics["pr_auc"]
        and metrics["recall"] >= baseline_metrics["recall"]
    )