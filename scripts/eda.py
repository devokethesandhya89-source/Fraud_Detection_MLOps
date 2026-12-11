import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ml.data.ingestion import DEFAULT_DATA_PATH, PROJECT_ROOT, load_transactions
from ml.data.validation import validate_transactions


def run_eda(data_path: str | Path = DEFAULT_DATA_PATH) -> dict:
    frame = validate_transactions(load_transactions(data_path, max_rows=None))
    reports = PROJECT_ROOT / "artifacts" / "reports"
    plots = PROJECT_ROOT / "artifacts" / "plots"
    reports.mkdir(parents=True, exist_ok=True)
    plots.mkdir(parents=True, exist_ok=True)
    class_counts = frame.groupby("isFraud").size().rename("transactions").to_frame()
    (class_counts
     .assign(fraud_rate=lambda result: result["transactions"] / len(frame))
     .to_csv(reports / "fraud_class_distribution.csv"))
    type_summary = (frame.groupby("type", observed=True)["isFraud"].agg(["count", "mean"])
     .rename(columns={"count": "transactions", "mean": "fraud_rate"})
    )
    type_summary.to_csv(reports / "fraud_rate_by_transaction_type.csv")
    figure, axis = plt.subplots(figsize=(7, 4))
    axis.bar(["Legitimate", "Fraud"], class_counts["transactions"].tolist(),
             color=["#3984f5", "#ed6a78"])
    axis.set_yscale("log")
    axis.set_ylabel("Transaction count (log scale)")
    axis.set_title("PaySim class distribution")
    figure.tight_layout()
    figure.savefig(plots / "fraud_class_distribution.png", dpi=150)
    plt.close(figure)
    figure, axis = plt.subplots(figsize=(8, 4))
    axis.bar(type_summary.index, type_summary["fraud_rate"], color="#4c91f5")
    axis.set_ylabel("Fraud rate")
    axis.set_title("Fraud rate by transaction type")
    axis.tick_params(axis="x", rotation=20)
    figure.tight_layout()
    figure.savefig(plots / "fraud_rate_by_transaction_type.png", dpi=150)
    plt.close(figure)
    result = {
        "rows": len(frame),
        "columns": list(frame.columns),
        "fraud_count": int(frame["isFraud"].sum()),
        "fraud_rate": float(frame["isFraud"].mean()),
        "missing_values": {key: int(value) for key, value in frame.isna().sum().items()},
        "transaction_types": frame["type"].value_counts().to_dict(),
    }
    (reports / "eda_summary.json").write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    print(json.dumps(run_eda(), indent=2))
