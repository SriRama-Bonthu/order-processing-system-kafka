def test_post_and_get_order(client):
    payload = {
        "user_id": "7ef08eda-14f9-476f-a3be-a39f8d6f706f",
        "items": [{"sku": "SKU-IPHONE-15", "quantity": 1}],
    }

    post_response = client.post("/api/orders", json=payload)
    assert post_response.status_code == 202
    body = post_response.json()
    assert body["status"] == "PENDING"

    get_response = client.get(f"/api/orders/{body['order_id']}")
    assert get_response.status_code == 200
    order = get_response.json()
    assert order["order_id"] == body["order_id"]
    assert order["status"] == "PENDING"


def test_post_order_validation_error(client):
    invalid_payload = {
        "user_id": "too-short",
        "items": [{"sku": "", "quantity": 0}],
    }
    response = client.post("/api/orders", json=invalid_payload)
    assert response.status_code == 400
    assert response.json()["error"] == "ValidationError"
