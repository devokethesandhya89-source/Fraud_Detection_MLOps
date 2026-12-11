from ml.models.train import train_model


def retrain(max_rows: int | None = 300_000, promote: bool = True) -> dict:
    return train_model(max_rows=max_rows, promote=promote)