
def create_payload():
    return {
        "sourceType": "publication",
        "sourceId": "pub_123",
        "title": "Instagram reel draft",
        "description": "Needs final approval",
        "reviewerUserIds": ["usr_1", "usr_2"],
    }


def test_create_and_get_request(client, auth_headers):
    r = client.post("/api/v1/workspaces/ws_1/approval-requests", json=create_payload(), headers=auth_headers)
    assert r.status_code == 201
    created = r.json()
    assert created["status"] == "pending"
    assert created["workspaceId"] == "ws_1"

    r = client.get(f"/api/v1/workspaces/ws_1/approval-requests/{created['id']}", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["id"] == created["id"]


def test_workspace_isolation(client, auth_headers):
    r = client.post("/api/v1/workspaces/ws_1/approval-requests", json=create_payload(), headers=auth_headers)
    request_id = r.json()["id"]

    other_headers = auth_headers | {"X-Workspace-Id": "ws_2"}
    r = client.get(f"/api/v1/workspaces/ws_2/approval-requests/{request_id}", headers=other_headers)
    assert r.status_code == 404

    r = client.get(f"/api/v1/workspaces/ws_1/approval-requests/{request_id}", headers=other_headers)
    assert r.status_code == 403


def test_idempotent_create(client, auth_headers):
    headers = auth_headers | {"Idempotency-Key": "create-123"}
    r1 = client.post("/api/v1/workspaces/ws_1/approval-requests", json=create_payload(), headers=headers)
    r2 = client.post("/api/v1/workspaces/ws_1/approval-requests", json=create_payload(), headers=headers)
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r1.json()["id"] == r2.json()["id"]

    list_r = client.get("/api/v1/workspaces/ws_1/approval-requests", headers=auth_headers)
    assert len(list_r.json()["items"]) == 1


def test_idempotency_rejects_different_body(client, auth_headers):
    headers = auth_headers | {"Idempotency-Key": "create-123"}
    r1 = client.post("/api/v1/workspaces/ws_1/approval-requests", json=create_payload(), headers=headers)
    payload2 = create_payload() | {"title": "Different"}
    r2 = client.post("/api/v1/workspaces/ws_1/approval-requests", json=payload2, headers=headers)
    assert r1.status_code == 201
    assert r2.status_code == 409


def test_final_state_cannot_change(client, auth_headers):
    r = client.post("/api/v1/workspaces/ws_1/approval-requests", json=create_payload(), headers=auth_headers)
    request_id = r.json()["id"]

    approve = client.post(
        f"/api/v1/workspaces/ws_1/approval-requests/{request_id}/approve",
        json={"comment": "Approved"},
        headers=auth_headers,
    )
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"

    reject = client.post(
        f"/api/v1/workspaces/ws_1/approval-requests/{request_id}/reject",
        json={"reason": "Brand tone is wrong"},
        headers=auth_headers,
    )
    assert reject.status_code == 409


def test_permissions(client, auth_headers):
    no_create = auth_headers | {"X-Actions": "approval:read"}
    r = client.post("/api/v1/workspaces/ws_1/approval-requests", json=create_payload(), headers=no_create)
    assert r.status_code == 403
