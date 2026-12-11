from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_PATH = (
    PROJECT_ROOT / "data" / "raw" / "PS_20174392719_1491204439457_log.csv"
)
REQUIRED_COLUMNS = {
    "step",
    "type",
    "amount",
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
}


def load_transactions(
    path: str | Path = DEFAULT_DATA_PATH, max_rows: int | None = None
) -> pd.DataFrame:
    """Load the real PaySim CSV and fail clearly if it is unavailable or malformed."""
    csv_path = Path(path)
    if not csv_path.is_file():
        raise FileNotFoundError(
            f"PaySim dataset not found at {csv_path}. Download "
            "PS_20174392719_1491204439457_log.csv from Kaggle and place it in data/raw/."
        )
    frame = pd.read_csv(
        csv_path,
        usecols=lambda column: column in REQUIRED_COLUMNS,
        dtype={"type": "category"},
    )
    missing = REQUIRED_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(f"PaySim CSV is missing required columns: {sorted(missing)}")
    if max_rows is not None and len(frame) > max_rows:
        if max_rows < 2:
            raise ValueError("max_rows must be at least 2 to include both classes.")
        # Sampling across the full file avoids taking only the early, mostly-legitimate
        # portion of PaySim. The actual labels remain those from the supplied dataset.
        labels = frame["isFraud"]
        groups = [
            group.sample(
                n=max(
                    1,
                    round(max_rows * len(group) / len(frame)),
                ),
                random_state=42,
            )
            for _, group in frame.groupby(labels, sort=False)
        ]
        frame = pd.concat(groups).sample(frac=1, random_state=42)
        if len(frame) > max_rows:
            frame = frame.sample(n=max_rows, random_state=42)
    return frame