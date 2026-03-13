from fastapi import FastAPI
from sqlalchemy import text

from .database import SessionLocal
from .kafka_consumer import NotificationConsumerWorker
from .logging_config import configure_logging

configure_logging()

app = FastAPI(title="Notification Service", version="1.0.0")
consumer = NotificationConsumerWorker()


@app.on_event("startup")
def startup() -> None:
    consumer.start()


@app.on_event("shutdown")
def shutdown() -> None:
    consumer.stop()


@app.get("/health")
def health() -> dict:
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "consumer_running": consumer.is_running()}
    finally:
        db.close()
