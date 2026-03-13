import logging

from sqlalchemy.orm import Session

from .models import ProcessedEvent

logger = logging.getLogger(__name__)
CONSUMER_ID = "notification-service"


def process_notification_event(db: Session, event_payload: dict) -> bool:
    event_id = event_payload["event_id"]
    existing = db.get(ProcessedEvent, (CONSUMER_ID, event_id))
    if existing:
        logger.info("Skipping duplicate notification event", extra={"correlation_id": event_id})
        return False

    event_type = event_payload.get("event_type", "Unknown")
    order_id = event_payload.get("order", {}).get("order_id", "unknown")

    logger.info(
        "Simulated notification dispatch",
        extra={"correlation_id": event_id},
    )
    logger.info(f"Notification event_type={event_type} order_id={order_id}", extra={"correlation_id": event_id})

    db.add(ProcessedEvent(consumer_id=CONSUMER_ID, event_id=event_id))
    db.commit()
    return True
