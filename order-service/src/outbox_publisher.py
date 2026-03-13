import logging
import threading
import time
from datetime import datetime, timezone

from sqlalchemy import select

from .config import settings
from .database import SessionLocal
from .kafka_producer import ProducerClient
from .models import OutboxEvent

logger = logging.getLogger(__name__)


class OutboxPublisher:
    def __init__(self) -> None:
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._producer: ProducerClient | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, name="outbox-publisher", daemon=True)
        self._thread.start()
        logger.info("Outbox publisher started")

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5)
        if self._producer:
            self._producer.close()
        logger.info("Outbox publisher stopped")

    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                if not self._producer:
                    self._producer = ProducerClient()
                self._process_batch()
            except Exception:
                logger.exception("Failed to process outbox batch")
            time.sleep(settings.outbox_poll_interval_seconds)

    def _process_batch(self) -> None:
        db = SessionLocal()
        try:
            pending_events = db.execute(
                select(OutboxEvent)
                .where(OutboxEvent.processed.is_(False))
                .order_by(OutboxEvent.created_at)
                .limit(50)
            ).scalars().all()

            for event in pending_events:
                if not self._producer:
                    break
                self._producer.publish_order_created_event(event.payload, event.id)
                event.processed = True
                event.processed_at = datetime.now(timezone.utc)
                logger.info("Outbox event processed", extra={"correlation_id": event.id})

            if pending_events:
                db.commit()
        finally:
            db.close()
