import argparse
import json
import logging
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

from ml.data.ingestion import DEFAULT_DATA_PATH, PROJECT_ROOT, load_transactions
from ml.data.validation import validate_transactions
from ml.features.feature_engineering import build_features
from ml.data.preprocessing import make_preprocessor
from ml.models.evaluate import evaluate_probabilities, optimize_threshold
from mlops.retraining.validation import validate_candidate

LOGGER = logging.getLogger(__name__)
ARTIFACTS = PROJECT_ROOT / "artifacts"
PRODUCTION = PROJECT_ROOT / "models" / "production"
CANDIDATES = PROJECT_ROOT / "models" / "candidates"


def _estimators(seed: int, positive_weight: float):
    estimators = {
        "logistic_regression": LogisticRegression(
            class_weight="balanced", max_iter=300, solver="liblinear", random_state=seed
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=100,
            max_depth=16,
            min_samples_leaf=2,
            class_weight="balanced_subsample",
            n_jobs=-1,
            random_state=seed,
        ),
    }
    try:
        from xgboost import XGBClassifier

        estimators["xgboost"] = XGBClassifier(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.08,
            subsample=0.8,
            colsample_bytree=0.8,
            scale_pos_weight=positive_weight,
            eval_metric="logloss",
            n_jobs=-1,
            random_state=seed,
        )
    except ImportError:
        LOGGER.info("XGBoost is not installed; comparing available models only.")
    return estimators


def _track_mlflow(
    parameters: dict, validation: dict, test_metrics: dict, model_path: Path
) -> None:
    try:
        import mlflow
        import mlflow.sklearn
    except ImportError:
        LOGGER.warning("MLflow is not installed; local model artifacts are still saved.")
        return
    mlflow.set_tracking_uri(
        os.getenv(
            "MLFLOW_TRACKING_URI",
            f"sqlite:///{(PROJECT_ROOT / 'artifacts' / 'mlflow.db').as_posix()}",
        )
    )
    mlflow.set_experiment(os.getenv("MLFLOW_EXPERIMENT_NAME", "fraud-detection"))
    with mlflow.start_run():
        mlflow.log_params(parameters)
        tracked_metrics = {
            f"test_{key}": value
            for key, value in test_metrics.items()
            if isinstance(value, (float, int))
        }
        for model_name, metrics in validation.items():
            tracked_metrics.update(
                {
                    f"validation_{model_name}_{key}": value
                    for key, value in metrics.items()
                    if isinstance(value, (float, int))
                }
            )
        mlflow.log_metrics(tracked_metrics)
        mlflow.log_artifact(str(model_path), artifact_path="model")
        mlflow.log_artifact(str(ARTIFACTS / "metrics" / "evaluation.json"))


def train_model(
    data_path: str | Path = DEFAULT_DATA_PATH,
    max_rows: int | None = 300_000,
    seed: int = 42,
    promote: bool = True,
    use_smote: bool = False,
) -> dict:
    frame = validate_transactions(load_transactions(data_path, max_rows=max_rows))
    if frame["isFraud"].nunique() != 2:
        raise ValueError("Training requires examples from both fraud classes.")
    labels = frame.pop("isFraud").astype(int)
    features = build_features(frame)
    x_train, x_holdout, y_train, y_holdout = train_test_split(
        features, labels, test_size=0.4, stratify=labels, random_state=seed
    )
    x_validation, x_test, y_validation, y_test = train_test_split(
        x_holdout, y_holdout, test_size=0.5, stratify=y_holdout, random_state=seed
    )
    reference_dir = PROJECT_ROOT / "data" / "reference"
    reference_dir.mkdir(parents=True, exist_ok=True)
    x_train.loc[:, ["step", "amount"]].sample(
        n=min(5_000, len(x_train)), random_state=seed
    ).to_csv(reference_dir / "reference.csv", index=False)

    from sklearn.pipeline import Pipeline

    results = {}
    best_pipeline, best_name, best_pr_auc = None, "", -1.0
    if use_smote:
        try:
            from imblearn.over_sampling import SMOTENC
        except ImportError as error:
            raise RuntimeError("Install imbalanced-learn to enable --smote.") from error
        resampler = SMOTENC(
            categorical_features=[x_train.columns.get_loc("type")], random_state=seed
        )
        x_train, y_train = resampler.fit_resample(x_train, y_train)
    positive_weight = float((y_train == 0).sum() / max((y_train == 1).sum(), 1))
    for name, estimator in _estimators(seed, positive_weight).items():
        pipeline = Pipeline(
            [("preprocessor", make_preprocessor()), ("classifier", estimator)]
        )
        pipeline.fit(x_train, y_train)
        validation_probabilities = pipeline.predict_proba(x_validation)[:, 1]
        threshold = optimize_threshold(y_validation, validation_probabilities)
        metrics = evaluate_probabilities(y_validation, validation_probabilities, threshold)
        results[name] = {"threshold": threshold, **metrics}
        if metrics["pr_auc"] > best_pr_auc:
            best_pipeline, best_name, best_pr_auc = pipeline, name, metrics["pr_auc"]

    assert best_pipeline is not None
    threshold = results[best_name]["threshold"]
    test_probabilities = best_pipeline.predict_proba(x_test)[:, 1]
    test_metrics = evaluate_probabilities(y_test, test_probabilities, threshold)
    version = datetime.now(timezone.utc).strftime("fraud-%Y%m%dT%H%M%S%fZ")
    bundle = {
        "pipeline": best_pipeline,
        "threshold": threshold,
        "model_version": version,
        "model_name": best_name,
        "features": list(features.columns),
    }
    CANDIDATES.mkdir(parents=True, exist_ok=True)
    candidate_dir = CANDIDATES / version
    candidate_dir.mkdir()
    model_path = candidate_dir / "model.joblib"
    joblib.dump(bundle, model_path)
    report = {
        "model_version": version,
        "model_name": best_name,
        "training_rows": len(frame),
        "fraud_rate": float(labels.mean()),
        "validation": results,
        "test": test_metrics,
        "parameters": {"seed": seed, "max_rows": max_rows, "use_smote": use_smote},
    }
    (candidate_dir / "metrics.json").write_text(json.dumps(report, indent=2))
    ARTIFACTS.joinpath("metrics").mkdir(parents=True, exist_ok=True)
    (ARTIFACTS / "metrics" / "evaluation.json").write_text(
        json.dumps(report, indent=2)
    )
    _track_mlflow(
        {
            **report["parameters"],
            "model_name": best_name,
            "model_version": version,
        },
        results,
        test_metrics,
        model_path,
    )
    baseline_metrics = None
    current_metrics_path = PRODUCTION / "metrics.json"
    if (PRODUCTION / "model.joblib").is_file():
        if not current_metrics_path.is_file():
            report["promotion_rejection_reason"] = (
                "The current production model has no validation metrics for comparison."
            )
        else:
            baseline_report = json.loads(current_metrics_path.read_text())
            baseline_metrics = baseline_report.get("test")
    promotable = validate_candidate(test_metrics, baseline_metrics=baseline_metrics)
    if promote and promotable:
        PRODUCTION.mkdir(parents=True, exist_ok=True)
        production_model = PRODUCTION / "model.joblib"
        if production_model.exists():
            shutil.copy2(production_model, PRODUCTION / "model.previous.joblib")
            if current_metrics_path.is_file():
                shutil.copy2(current_metrics_path, PRODUCTION / "metrics.previous.json")
        shutil.copy2(model_path, production_model)
        current_metrics_path.write_text(json.dumps(report, indent=2))
        report["promoted"] = True
    else:
        report["promoted"] = False
        if promote and "promotion_rejection_reason" not in report:
            report["promotion_rejection_reason"] = (
                "Candidate failed minimum quality checks or regressed against production."
            )
    LOGGER.info("Training complete: %s; promoted=%s", best_name, report["promoted"])
    return report


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Train and evaluate fraud models.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH)
    parser.add_argument("--max-rows", type=int, default=300_000)
    parser.add_argument("--no-promote", action="store_true")
    parser.add_argument("--smote", action="store_true")
    args = parser.parse_args()
    report = train_model(
        args.data,
        args.max_rows,
        promote=not args.no_promote,
        use_smote=args.smote,
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()