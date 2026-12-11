from sklearn.linear_model import LogisticRegression


def build_estimator(random_state: int = 42):
    return LogisticRegression(
        class_weight="balanced",
        max_iter=300,
        solver="liblinear",
        random_state=random_state,
    )