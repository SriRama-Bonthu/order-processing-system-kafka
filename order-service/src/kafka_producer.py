import json
import logging

from kafka import KafkaProducer

from .config import settings

logger = logging.getLogger(__name__)


class ProducerClient:
    def __init__(self) -> None:
        self._producer = KafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers,
            value_serializer=lambda value: json.dumps(value).encode("utf-8"),
            key_serializer=lambda value: value.encode("utf-8") if value else None,
            retries=5,
            acks="all",
            linger_ms=10,
        )

    def publish_order_created_event(self, payload: dict, event_id: str) -> None:
        self._producer.send(settings.order_created_topic, key=event_id, value=payload)
        self._producer.flush()
        logger.info("Published OrderCreated event", extra={"correlation_id": event_id})

    def close(self) -> None:
        self._producer.close()
