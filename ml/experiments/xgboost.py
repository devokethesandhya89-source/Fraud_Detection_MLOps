def build_estimator(random_state: int = 42, scale_pos_weight: float = 1.0):
    try:
        from xgboost import XGBClassifier
    except ImportError as error:
        raise RuntimeError("XGBoost is not installed.") from error
    return XGBClassifier(
        n_estimators=100,
        max_depth=6,
        learning_rate=0.08,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=scale_pos_weight,
        eval_metric="logloss",
        n_jobs=-1,
        random_state=random_state,
    )