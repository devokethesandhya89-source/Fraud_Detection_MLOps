from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config.settings import API_PREFIX, FRONTEND_ORIGIN
from backend.app.database.database import Base, engine
from backend.app.database import models  # noqa: F401
from backend.app.api.routes import analytics, model, monitoring, prediction, transactions

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Fraud Detection API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(prediction.router, prefix=API_PREFIX)
app.include_router(transactions.router, prefix=API_PREFIX)
app.include_router(analytics.router, prefix=API_PREFIX)
app.include_router(monitoring.router, prefix=API_PREFIX)
app.include_router(model.router, prefix=API_PREFIX)


@app.get("/health")
def health():
    metadata = model.model_metadata()
    return {
        "status": "ok",
        "model_ready": metadata["loaded"],
        "model_version": metadata.get("model_version"),
    }


@app.get("/")
def root():
    return {"name": "Fraud Detection API", "docs": "/docs", "health": "/health"}