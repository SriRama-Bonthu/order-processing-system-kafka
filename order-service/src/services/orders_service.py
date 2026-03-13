import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from ..models import Order, OutboxEvent
from ..schemas import CreateOrderRequest


class NotFoundError(Exception):
    pass


def create_order(db: Session, request: CreateOrderRequest) -> Order:
    order_id = str(uuid.uuid4())
    event_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)

    order = Order(
        id=order_id,
        user_id=request.user_id,
        items=[item.model_dump() for item in request.items],
        status="PENDING",
        event_id=event_id,
        created_at=now,
        updated_at=now,
    )

    event_payload = {
        "event_id": event_id,
        "event_type": "OrderCreated",
        "event_version": "v1",
        "occurred_at": now.isoformat(),
        "order": {
            "order_id": order_id,
            "user_id": request.user_id,
            "status": "PENDING",
            "items": [item.model_dump() for item in request.items],
        },
    }

    outbox = OutboxEvent(
        id=event_id,
        aggregate_type="Order",
        aggregate_id=order_id,
        event_type="OrderCreated",
        payload=event_payload,
        processed=False,
    )

    db.add(order)
    db.add(outbox)
    db.commit()
    db.refresh(order)
    return order


def get_order_by_id(db: Session, order_id: str) -> Order:
    order = db.get(Order, order_id)
    if not order:
        raise NotFoundError(f"Order {order_id} not found")
    return order
