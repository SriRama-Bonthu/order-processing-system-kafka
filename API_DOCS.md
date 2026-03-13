# API Documentation

The Order Service exposes FastAPI-generated OpenAPI docs:

- Swagger UI: `http://localhost:8080/docs`
- ReDoc: `http://localhost:8080/redoc`
- OpenAPI JSON: `http://localhost:8080/openapi.json`

## Endpoints

### POST /api/orders
Creates a new order and queues it for asynchronous processing.

Request body:

```json
{
  "user_id": "7ef08eda-14f9-476f-a3be-a39f8d6f706f",
  "items": [
    {"sku": "SKU-IPHONE-15", "quantity": 1},
    {"sku": "SKU-AIRPODS-PRO", "quantity": 2}
  ]
}
```

Success response (`202 Accepted`):

```json
{
  "order_id": "9b387f51-b8ba-4e8f-b95e-e576d8d56b47",
  "status": "PENDING"
}
```

Validation error (`400 Bad Request`):

```json
{
  "error": "ValidationError",
  "message": "Invalid request payload",
  "details": [
    {
      "loc": ["body", "items", 0, "quantity"],
      "msg": "Input should be greater than 0"
    }
  ]
}
```

### GET /api/orders/{orderId}
Fetches a single order.

Success response (`200 OK`):

```json
{
  "order_id": "9b387f51-b8ba-4e8f-b95e-e576d8d56b47",
  "status": "PROCESSING",
  "items": [
    {"sku": "SKU-IPHONE-15", "quantity": 1}
  ],
  "created_at": "2026-03-13T16:10:00",
  "updated_at": "2026-03-13T16:10:07"
}
```

Not found (`404 Not Found`):

```json
{
  "error": "NotFound",
  "message": "Order not found"
}
```
