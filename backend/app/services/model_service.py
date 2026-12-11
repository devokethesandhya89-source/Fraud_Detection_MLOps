from backend.app.ml.model_loader import model_metadata


def get_model_information() -> dict:
    return model_metadata()


def get_model_metrics() -> dict:
    metadata = get_model_information()
    return {"model_version": metadata.get("model_version"), "metrics": metadata.get("metrics", {})}