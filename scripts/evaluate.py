import json
from pathlib import Path

from ml.data.ingestion import DEFAULT_DATA_PATH
from ml.models.train import train_model

if __name__ == "__main__":
    report = train_model(DEFAULT_DATA_PATH, promote=False)
    Path("artifacts/metrics").mkdir(parents=True, exist_ok=True)
    Path("artifacts/metrics/evaluation.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report["test"], indent=2))