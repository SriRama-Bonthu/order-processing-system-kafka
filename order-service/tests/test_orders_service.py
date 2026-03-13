import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database import Base
from src.models import OutboxEvent
from src.schemas import CreateOrderRequest, OrderItem
from src.services.orders_service import NotFoundError, create_order, get_order_by_id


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


def test_create_order_persists_order_and_outbox(db_session):
    request = CreateOrderRequest(
        user_id="7ef08eda-14f9-476f-a3be-a39f8d6f706f",
        items=[OrderItem(sku="SKU-IPHONE-15", quantity=1)],
    )

    order = create_order(db_session, request)

    assert order.status == "PENDING"
    outbox = db_session.get(OutboxEvent, order.event_id)
    assert outbox is not None
    assert outbox.event_type == "OrderCreated"


def test_get_order_by_id_raises_for_unknown(db_session):
    with pytest.raises(NotFoundError):
        get_order_by_id(db_session, "missing-order-id")
