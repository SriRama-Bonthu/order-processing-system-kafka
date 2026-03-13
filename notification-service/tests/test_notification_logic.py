import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database import Base
from src.notification_logic import process_notification_event
from src.models import ProcessedEvent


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


def test_process_notification_event_persists_processed_marker(db_session):
    payload = {
        "event_id": "event-1",
        "event_type": "OrderCreated",
        "order": {"order_id": "order-1"},
    }

    first = process_notification_event(db_session, payload)
    second = process_notification_event(db_session, payload)

    assert first is True
    assert second is False
    marker = db_session.get(ProcessedEvent, ("notification-service", "event-1"))
    assert marker is not None
