from sklearn.ensemble import RandomForestClassifier


def build_estimator(random_state: int = 42):
    return RandomForestClassifier(
        n_estimators=100,
        max_depth=16,
        min_samples_leaf=2,
        class_weight="balanced_subsample",
        n_jobs=-1,
        random_state=random_state,
    )