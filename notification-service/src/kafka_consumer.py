import json
import logging
import threading
import time

from kafka import KafkaConsumer, KafkaProducer

from .config import settings
from .database import SessionLocal
from .notification_logic import process_notification_event

logger = logging.getLogger(__name__)


class NotificationConsumerWorker:
    def __init__(self) -> None:
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._producer = KafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers,
            value_serializer=lambda value: json.dumps(value).encode("utf-8"),
            key_serializer=lambda value: value.encode("utf-8") if value else None,
            retries=5,
            acks="all",
        )
        self._running = False

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, name="notification-consumer", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=10)
        self._producer.close()

    def is_running(self) -> bool:
        return self._running

    def _run(self) -> None:
        consumer = KafkaConsumer(
            settings.order_created_topic,
            settings.inventory_updated_topic,
            settings.order_failed_topic,
            bootstrap_servers=settings.kafka_bootstrap_servers,
            group_id="notification-service-group",
            enable_auto_commit=False,
            value_deserializer=lambda value: json.loads(value.decode("utf-8")),
            auto_offset_reset="earliest",
            consumer_timeout_ms=1000,
        )
        self._running = True
        try:
            while not self._stop_event.is_set():
                for message in consumer:
                    if self._stop_event.is_set():
                        break
                    self._handle_message(message.value)
                    consumer.commit()
                time.sleep(0.2)
        finally:
            self._running = False
            consumer.close()

    def _handle_message(self, payload: dict) -> None:
        event_id = payload.get("event_id", "unknown")

        for attempt in range(1, settings.max_retries + 1):
            try:
                db = SessionLocal()
                try:
                    process_notification_event(db, payload)
                finally:
                    db.close()
                return
            except Exception as exc:
                logger.exception(
                    "Notification consumer failed processing attempt",
                    extra={"correlation_id": event_id},
                )
                if attempt == settings.max_retries:
                    dlq_event = {
                        "event_id": event_id,
                        "error": str(exc),
                        "failed_payload": payload,
                        "source": "notification-service",
                    }
                    self._producer.send(settings.notification_dlq_topic, key=event_id, value=dlq_event)
                    self._producer.flush()
                    logger.error("Message moved to DLQ", extra={"correlation_id": event_id})
                    return
                time.sleep(2 ** (attempt - 1))
