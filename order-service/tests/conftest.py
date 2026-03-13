import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ["KAFKA_BOOTSTRAP_SERVERS"] = "localhost:9092"

from src.database import Base
from src.main import app, outbox_publisher
from src.api.orders import get_db


@pytest.fixture()
def client():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, future=True)
    TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    # Keep API tests deterministic without requiring Kafka.
    outbox_publisher.start = lambda: None
    outbox_publisher.stop = lambda: None

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
