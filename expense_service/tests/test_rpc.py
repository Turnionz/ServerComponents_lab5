from unittest.mock import patch


def test_create_record_rest_success(client, mock_grpc_valid_user):
    cat_res = client.post(
        "/category",
        headers={"Authorization": "Bearer valid-token"},
        json={"name": "Food"},
    )
    assert cat_res.status_code == 201
    cat_id = cat_res.get_json()["id"]

    rec_res = client.post(
        "/record",
        headers={"Authorization": "Bearer valid-token"},
        json={"category_id": cat_id, "amount": 125.5},
    )
    assert rec_res.status_code == 201
    assert rec_res.get_json()["amount"] == 125.5


def test_create_record_rest_forbidden(client):
    with patch(
        "app.views.record.verify_user_via_grpc",
        return_value=(False, None, []),
    ):
        res = client.post(
            "/record",
            headers={"Authorization": "Bearer bad-token"},
            json={"category_id": 1, "amount": 50.0},
        )
    assert res.status_code == 403


def test_json_rpc_batch_create_records(client, mock_grpc_valid_user):
    cat_res = client.post(
        "/category",
        headers={"Authorization": "Bearer valid-token"},
        json={"name": "Transport"},
    )
    cat_id = cat_res.get_json()["id"]

    batch_payload = [
        {
            "jsonrpc": "2.0",
            "method": "create_record",
            "params": {"user_id": 1, "category_id": cat_id, "amount": 100.0},
            "id": 1,
        },
        {
            "jsonrpc": "2.0",
            "method": "create_record",
            "params": {"user_id": 1, "category_id": cat_id, "amount": 45.5},
            "id": 2,
        },
    ]

    res = client.post(
        "/rpc",
        headers={"Authorization": "Bearer valid-token"},
        json=batch_payload,
    )
    assert res.status_code == 200
    data = res.get_json()
    assert len(data) == 2
    assert data[0]["result"]["status"] == "created"
    assert data[1]["id"] == 2
