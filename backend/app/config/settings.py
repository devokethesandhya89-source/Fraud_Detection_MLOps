import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATABASE_URL = os.getenv(
    "DATABASE_URL", f"sqlite:///{(PROJECT_ROOT / 'artifacts' / 'fraud.db').as_posix()}"
)
MODEL_PATH = Path(
    os.getenv("MODEL_PATH", str(PROJECT_ROOT / "models" / "production" / "model.joblib"))
)
API_PREFIX = "/api"
ENABLE_RETRAINING = os.getenv("ENABLE_RETRAINING", "false").lower() == "true"
MAX_BATCH_SIZE = int(os.getenv("MAX_BATCH_SIZE", "500"))
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")