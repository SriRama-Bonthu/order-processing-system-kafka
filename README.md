# Event-Driven Order Processing System (Kafka + FastAPI + MySQL)

This repository implements a resilient event-driven order processing architecture with:

- Order Service (REST API + Transactional Outbox + Kafka producer)
- Inventory Service (Kafka consumer + idempotent stock deduction + status updates)
- Notification Service (Kafka consumer + idempotent notification simulation)
- Apache Kafka + Zookeeper for asynchronous messaging
- MySQL for persistence and idempotency tracking

## Architecture Summary

1. Client calls `POST /api/orders` on Order Service.
2. Order Service stores order and outbox event atomically in one DB transaction.
3. Background outbox publisher sends `OrderCreated` to Kafka.
4. Inventory Service consumes `OrderCreated` and processes idempotently.
5. Inventory Service publishes either:
   - `InventoryUpdated` (success), or
   - `OrderFailed` (insufficient stock or missing SKU).
6. Notification Service consumes `OrderCreated`, `InventoryUpdated`, and `OrderFailed` and logs notification actions idempotently.
7. Both consumer services apply retries with exponential backoff and move persistent failures to DLQ topics.

## Event Schemas

### OrderCreated (`order.created.v1`)

```json
{
  "event_id": "uuid",
  "event_type": "OrderCreated",
  "event_version": "v1",
  "occurred_at": "ISO-8601",
  "order": {
    "order_id": "uuid",
    "user_id": "uuid",
    "status": "PENDING",
    "items": [{"sku": "SKU-IPHONE-15", "quantity": 1}]
  }
}
```

### InventoryUpdated (`inventory.updated.v1`)

```json
{
  "event_id": "uuid",
  "event_type": "InventoryUpdated",
  "event_version": "v1",
  "occurred_at": "ISO-8601",
  "order": {
    "order_id": "uuid",
    "user_id": "uuid",
    "status": "PENDING",
    "items": [{"sku": "SKU-IPHONE-15", "quantity": 1}]
  }
}
```

### OrderFailed (`order.failed.v1`)

```json
{
  "event_id": "uuid",
  "event_type": "OrderFailed",
  "event_version": "v1",
  "occurred_at": "ISO-8601",
  "reason": "Insufficient stock for SKU-IPHONE-15",
  "order": {
    "order_id": "uuid",
    "user_id": "uuid",
    "status": "PENDING",
    "items": [{"sku": "SKU-IPHONE-15", "quantity": 1000}]
  }
}
```

## Project Structure

```text
.
├── docker-compose.yml
├── .env.example
├── order-service/
├── inventory-service/
├── notification-service/
├── sql/
│   └── init.sql
├── README.md
└── API_DOCS.md
```

## Prerequisites

- Docker + Docker Compose

## Setup and Run

1. From repository root, optionally copy env file:

```bash
cp .env.example .env
```

2. Start everything:

```bash
docker-compose up --build
```

3. Verify health endpoints:

- Order Service: `http://localhost:8080/health`
- Inventory Service: `http://localhost:8081/health`
- Notification Service: `http://localhost:8082/health`

## API Usage

Create order:

```bash
curl -X POST http://localhost:8080/api/orders \
  -H "Content-Type: application/json" \
  -d '{
    "user_id":"7ef08eda-14f9-476f-a3be-a39f8d6f706f",
    "items":[{"sku":"SKU-IPHONE-15","quantity":1}]
  }'
```

Get order:

```bash
curl http://localhost:8080/api/orders/<order_id>
```

## Testing

Run tests for each service locally:

```bash
cd order-service && pytest -q
cd ../inventory-service && pytest -q
cd ../notification-service && pytest -q
```

## Idempotency Strategy

- `processed_events` table uses `(consumer_id, event_id)` as composite primary key.
- Inventory and Notification services check this table before processing an event.
- Duplicate events are safely ignored.

## Transactional Outbox Strategy

- Order creation writes to both `orders` and `outbox_events` in the same transaction.
- Background outbox poller publishes unprocessed events to Kafka.
- Events are marked `processed=true` only after successful publish.

## DLQ and Retry Strategy

- Consumer retries use exponential backoff (`1s`, `2s`, `4s` by default for max 3 attempts).
- Persistent failures are moved to:
  - `inventory.dlq.v1`
  - `notification.dlq.v1`

## Logging and Observability

- Services emit JSON structured logs.
- Correlation IDs are logged through `event_id` where applicable.

## Notes

- This implementation uses one MySQL instance and one schema (`orderdb`) for simplicity in local orchestration, while keeping service codepaths logically separated.
- Notification behavior is simulated via structured logs.
