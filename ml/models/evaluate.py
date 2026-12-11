from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def evaluate_probabilities(y_true, probabilities, threshold: float) -> dict:
    predictions = (probabilities >= threshold).astype(int)
    return {
        "precision": float(precision_score(y_true, predictions, zero_division=0)),
        "recall": float(recall_score(y_true, predictions, zero_division=0)),
        "f1": float(f1_score(y_true, predictions, zero_division=0)),
        "pr_auc": float(average_precision_score(y_true, probabilities)),
        "roc_auc": float(roc_auc_score(y_true, probabilities)),
        "confusion_matrix": confusion_matrix(y_true, predictions).tolist(),
        "threshold": float(threshold),
    }


def optimize_threshold(y_true, probabilities) -> float:
    best_threshold, best_f1 = 0.5, -1.0
    for threshold in [index / 100 for index in range(5, 96, 5)]:
        score = f1_score(
            y_true, probabilities >= threshold, zero_division=0
        )
        if score > best_f1:
            best_threshold, best_f1 = threshold, score
    return best_threshold