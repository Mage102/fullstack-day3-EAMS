"""
Tests for asset management:
  - Create asset
  - Duplicate asset_tag
  - Unauthorized creation
  - List assets with filters
  - Update asset
  - Soft delete
"""
import pytest
from tests.conftest import make_user, make_department, auth_headers
from app.models.user import UserRole


ASSET_PAYLOAD = {
    "asset_tag": "LT-001",
    "asset_type": "LAPTOP",
    "brand": "Dell",
    "model": "Latitude 5520",
}


def _it_headers(client, db):
    make_user(db, email="it@test.com", role=UserRole.IT_ADMIN)
    return auth_headers(client, "it@test.com")


def _emp_headers(client, db):
    make_user(db, email="emp@test.com", role=UserRole.EMPLOYEE)
    return auth_headers(client, "emp@test.com")


# ── Create Asset ────────────────────────────────────────────────────────────

def test_create_asset_success(client, db):
    headers = _it_headers(client, db)
    resp = client.post("/itadmin/assets", json=ASSET_PAYLOAD, headers=headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["asset_tag"] == "LT-001"
    assert data["asset_type"] == "LAPTOP"
    assert data["status"] == "AVAILABLE"


def test_create_asset_duplicate_tag(client, db):
    headers = _it_headers(client, db)
    client.post("/itadmin/assets", json=ASSET_PAYLOAD, headers=headers)
    # Try to create again with same tag
    resp = client.post("/itadmin/assets", json=ASSET_PAYLOAD, headers=headers)
    assert resp.status_code == 409
    assert "already exists" in resp.json()["detail"]


def test_create_asset_unauthorized_employee(client, db):
    _it_headers(client, db)  # create IT admin but login as employee
    emp_headers = _emp_headers(client, db)
    resp = client.post("/itadmin/assets", json=ASSET_PAYLOAD, headers=emp_headers)
    assert resp.status_code == 403


def test_create_asset_unauthorized_no_token(client, db):
    resp = client.post("/itadmin/assets", json=ASSET_PAYLOAD)
    assert resp.status_code == 401


def test_create_asset_superadmin(client, db):
    make_user(db, email="super@test.com", role=UserRole.SUPERADMIN)
    headers = auth_headers(client, "super@test.com")
    resp = client.post("/superadmin/assets", json=ASSET_PAYLOAD, headers=headers)
    assert resp.status_code == 201


# ── List Assets ─────────────────────────────────────────────────────────────

def test_list_assets_empty(client, db):
    headers = _it_headers(client, db)
    resp = client.get("/itadmin/assets", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["total"] == 0
    assert resp.json()["items"] == []


def test_list_assets_with_data(client, db):
    headers = _it_headers(client, db)
    client.post("/itadmin/assets", json=ASSET_PAYLOAD, headers=headers)
    client.post("/itadmin/assets", json={**ASSET_PAYLOAD, "asset_tag": "LT-002"}, headers=headers)
    resp = client.get("/itadmin/assets", headers=headers)
    assert resp.json()["total"] == 2


def test_list_assets_filter_by_status(client, db):
    headers = _it_headers(client, db)
    client.post("/itadmin/assets", json=ASSET_PAYLOAD, headers=headers)
    resp = client.get("/itadmin/assets?status=AVAILABLE", headers=headers)
    assert resp.json()["total"] == 1
    resp2 = client.get("/itadmin/assets?status=ASSIGNED", headers=headers)
    assert resp2.json()["total"] == 0


def test_list_assets_filter_by_type(client, db):
    headers = _it_headers(client, db)
    client.post("/itadmin/assets", json=ASSET_PAYLOAD, headers=headers)
    client.post("/itadmin/assets", json={**ASSET_PAYLOAD, "asset_tag": "MON-001", "asset_type": "MONITOR"}, headers=headers)
    resp = client.get("/itadmin/assets?asset_type=LAPTOP", headers=headers)
    assert resp.json()["total"] == 1


def test_list_assets_search_by_tag(client, db):
    headers = _it_headers(client, db)
    client.post("/itadmin/assets", json=ASSET_PAYLOAD, headers=headers)
    resp = client.get("/itadmin/assets?search=LT-001", headers=headers)
    assert resp.json()["total"] == 1
    resp2 = client.get("/itadmin/assets?search=NOMATCH", headers=headers)
    assert resp2.json()["total"] == 0


def test_list_assets_pagination(client, db):
    headers = _it_headers(client, db)
    for i in range(5):
        client.post("/itadmin/assets", json={**ASSET_PAYLOAD, "asset_tag": f"LT-{i:03}"}, headers=headers)
    resp = client.get("/itadmin/assets?page=1&size=2", headers=headers)
    data = resp.json()
    assert data["total"] == 5
    assert len(data["items"]) == 2
    assert data["pages"] == 3


# ── Update Asset ────────────────────────────────────────────────────────────

def test_update_asset(client, db):
    headers = _it_headers(client, db)
    create_resp = client.post("/itadmin/assets", json=ASSET_PAYLOAD, headers=headers)
    asset_id = create_resp.json()["id"]
    resp = client.put(f"/itadmin/assets/{asset_id}", json={"brand": "Lenovo"}, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["brand"] == "Lenovo"


def test_update_nonexistent_asset(client, db):
    headers = _it_headers(client, db)
    resp = client.put("/itadmin/assets/9999", json={"brand": "X"}, headers=headers)
    assert resp.status_code == 404


# ── Soft Delete ─────────────────────────────────────────────────────────────

def test_soft_delete_asset(client, db):
    make_user(db, email="super@test.com", role=UserRole.SUPERADMIN)
    headers = auth_headers(client, "super@test.com")
    create_resp = client.post("/superadmin/assets", json=ASSET_PAYLOAD, headers=headers)
    asset_id = create_resp.json()["id"]
    del_resp = client.delete(f"/superadmin/assets/{asset_id}", headers=headers)
    assert del_resp.status_code == 200
    # Asset should no longer appear in listing
    list_resp = client.get("/itadmin/assets", headers=auth_headers(client, "super@test.com"))
    assert list_resp.json()["total"] == 0


def test_delete_nonexistent_asset(client, db):
    make_user(db, email="super@test.com", role=UserRole.SUPERADMIN)
    headers = auth_headers(client, "super@test.com")
    resp = client.delete("/superadmin/assets/9999", headers=headers)
    assert resp.status_code == 404
