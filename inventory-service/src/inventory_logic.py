from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Inventory, Order, ProcessedEvent

CONSUMER_ID = "inventory-service"


@dataclass
class InventoryResult:
    order_status: str
    success: bool
    reason: str | None = None


def process_order_created_event(db: Session, event_payload: dict) -> InventoryResult:
    event_id = event_payload["event_id"]
    order_data = event_payload["order"]
    order_id = order_data["order_id"]
    items = order_data["items"]

    existing = db.get(ProcessedEvent, (CONSUMER_ID, event_id))
    if existing:
        return InventoryResult(order_status="PROCESSING", success=True, reason="duplicate-event")

    order = db.get(Order, order_id)
    if not order:
        raise ValueError(f"Order not found: {order_id}")

    locked_inventory = {}
    for item in items:
        sku = item["sku"]
        quantity = int(item["quantity"])
        inventory_row = db.execute(
            select(Inventory).where(Inventory.sku == sku).with_for_update()
        ).scalar_one_or_none()
        if not inventory_row:
            order.status = "FAILED"
            db.add(ProcessedEvent(consumer_id=CONSUMER_ID, event_id=event_id))
            db.commit()
            return InventoryResult(order_status="FAILED", success=False, reason=f"SKU {sku} missing")

        if inventory_row.stock < quantity:
            order.status = "FAILED"
            db.add(ProcessedEvent(consumer_id=CONSUMER_ID, event_id=event_id))
            db.commit()
            return InventoryResult(order_status="FAILED", success=False, reason=f"Insufficient stock for {sku}")

        locked_inventory[sku] = (inventory_row, quantity)

    for sku, (inventory_row, quantity) in locked_inventory.items():
        inventory_row.stock -= quantity

    order.status = "PROCESSING"
    db.add(ProcessedEvent(consumer_id=CONSUMER_ID, event_id=event_id))
    db.commit()
    return InventoryResult(order_status="PROCESSING", success=True)
