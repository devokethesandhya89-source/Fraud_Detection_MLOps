class ModelUnavailableError(RuntimeError):
    """Raised when prediction is requested without a valid production model."""