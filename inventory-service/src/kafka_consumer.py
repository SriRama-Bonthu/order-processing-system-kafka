import json
import logging
import threading
import time

from kafka import KafkaConsumer

from .config import settings
from .database import SessionLocal
from .inventory_logic import process_order_created_event
from .kafka_utils import build_producer

logger = logging.getLogger(__name__)


class InventoryConsumerWorker:
    def __init__(self) -> None:
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._producer = build_producer()
        self._running = False

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, name="inventory-consumer", daemon=True)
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
            bootstrap_servers=settings.kafka_bootstrap_servers,
            group_id="inventory-service-group",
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
                    result = process_order_created_event(db, payload)
                finally:
                    db.close()

                if result.success:
                    event = {
                        "event_id": event_id,
                        "event_type": "InventoryUpdated",
                        "event_version": "v1",
                        "occurred_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                        "order": payload["order"],
                    }
                    self._producer.send(settings.inventory_updated_topic, key=event_id, value=event)
                    self._producer.flush()
                    logger.info("Inventory updated", extra={"correlation_id": event_id})
                else:
                    event = {
                        "event_id": event_id,
                        "event_type": "OrderFailed",
                        "event_version": "v1",
                        "occurred_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                        "reason": result.reason,
                        "order": payload["order"],
                    }
                    self._producer.send(settings.order_failed_topic, key=event_id, value=event)
                    self._producer.flush()
                    logger.info("Order failed due to inventory", extra={"correlation_id": event_id})
                return
            except Exception as exc:
                logger.exception(
                    "Inventory consumer failed processing attempt",
                    extra={"correlation_id": event_id},
                )
                if attempt == settings.max_retries:
                    dlq_event = {
                        "event_id": event_id,
                        "error": str(exc),
                        "failed_payload": payload,
                        "source": "inventory-service",
                    }
                    self._producer.send(settings.inventory_dlq_topic, key=event_id, value=dlq_event)
                    self._producer.flush()
                    logger.error("Message moved to DLQ", extra={"correlation_id": event_id})
                    return
                time.sleep(2 ** (attempt - 1))
