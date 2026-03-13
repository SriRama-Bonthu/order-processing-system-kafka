import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database import Base
from src.inventory_logic import process_order_created_event
from src.models import Inventory, Order


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, future=True)
    TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


def test_process_order_created_event_deducts_stock(db_session):
    db_session.add(
        Order(
            id="order-1",
            user_id="7ef08eda-14f9-476f-a3be-a39f8d6f706f",
            items=[{"sku": "SKU-IPHONE-15", "quantity": 1}],
            status="PENDING",
            event_id="event-1",
        )
    )
    db_session.add(Inventory(sku="SKU-IPHONE-15", name="iPhone 15", stock=10))
    db_session.commit()

    event_payload = {
        "event_id": "event-1",
        "order": {
            "order_id": "order-1",
            "items": [{"sku": "SKU-IPHONE-15", "quantity": 2}],
        },
    }

    result = process_order_created_event(db_session, event_payload)
    updated_inventory = db_session.get(Inventory, "SKU-IPHONE-15")
    updated_order = db_session.get(Order, "order-1")

    assert result.success is True
    assert updated_inventory.stock == 8
    assert updated_order.status == "PROCESSING"


def test_process_order_created_event_marks_failed_on_insufficient_stock(db_session):
    db_session.add(
        Order(
            id="order-2",
            user_id="7ef08eda-14f9-476f-a3be-a39f8d6f706f",
            items=[{"sku": "SKU-IPHONE-15", "quantity": 1}],
            status="PENDING",
            event_id="event-2",
        )
    )
    db_session.add(Inventory(sku="SKU-IPHONE-15", name="iPhone 15", stock=1))
    db_session.commit()

    event_payload = {
        "event_id": "event-2",
        "order": {
            "order_id": "order-2",
            "items": [{"sku": "SKU-IPHONE-15", "quantity": 3}],
        },
    }

    result = process_order_created_event(db_session, event_payload)
    updated_inventory = db_session.get(Inventory, "SKU-IPHONE-15")
    updated_order = db_session.get(Order, "order-2")

    assert result.success is False
    assert "Insufficient stock" in (result.reason or "")
    assert updated_inventory.stock == 1
    assert updated_order.status == "FAILED"
