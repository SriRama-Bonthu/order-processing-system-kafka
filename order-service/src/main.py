import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .api.orders import router as orders_router
from .database import SessionLocal
from .logging_config import configure_logging
from .outbox_publisher import OutboxPublisher

configure_logging()
logger = logging.getLogger(__name__)

app = FastAPI(title="Order Service", version="1.0.0")
app.include_router(orders_router)
outbox_publisher = OutboxPublisher()


@app.on_event("startup")
def on_startup() -> None:
    outbox_publisher.start()


@app.on_event("shutdown")
def on_shutdown() -> None:
    outbox_publisher.stop()


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={
            "error": "ValidationError",
            "message": "Invalid request payload",
            "details": exc.errors(),
        },
    )


@app.get("/health")
def health() -> dict:
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "outbox_publisher_running": outbox_publisher.is_running()}
    finally:
        db.close()
