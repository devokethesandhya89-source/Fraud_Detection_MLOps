import os


def retraining_enabled() -> bool:
    return os.getenv("ENABLE_RETRAINING", "false").lower() == "true"