"""
Tests for asset requests:
  - Employee requests asset
  - IT Admin approves request (auto-assigns)
  - IT Admin rejects request
  - Employee views own requests
  - Cannot approve already-approved request
"""
import pytest
from tests.conftest import make_user, auth_headers
from app.models.user import UserRole


REQUEST_PAYLOAD = {"asset_type": "LAPTOP", "reason": "Need for remote work"}

ASSET_PAYLOAD = {
    "asset_tag": "LT-001",
    "asset_type": "LAPTOP",
    "brand": "HP",
    "model": "EliteBook",
}


def setup_users(client, db):
    it = make_user(db, name="IT Admin", email="it@test.com", role=UserRole.IT_ADMIN)
    emp = make_user(db, name="Employee", email="emp@test.com", role=UserRole.EMPLOYEE)
    it_hdrs = auth_headers(client, "it@test.com")
    emp_hdrs = auth_headers(client, "emp@test.com")
    return it, emp, it_hdrs, emp_hdrs


# ── Request Asset ───────────────────────────────────────────────────────────

def test_employee_can_request_asset(client, db):
    it, emp, it_hdrs, emp_hdrs = setup_users(client, db)
    resp = client.post("/employee/requests", json=REQUEST_PAYLOAD, headers=emp_hdrs)
    assert resp.status_code == 201
    data = resp.json()
    assert data["asset_type"] == "LAPTOP"
    assert data["status"] == "PENDING"
    assert data["employee_id"] == emp.id


def test_request_status_is_pending_by_default(client, db):
    it, emp, it_hdrs, emp_hdrs = setup_users(client, db)
    resp = client.post("/employee/requests", json=REQUEST_PAYLOAD, headers=emp_hdrs)
    assert resp.json()["status"] == "PENDING"


def test_it_admin_cannot_make_employee_request(client, db):
    # IT admin uses employee route — still allowed (any authenticated user can request)
    it, emp, it_hdrs, emp_hdrs = setup_users(client, db)
    resp = client.post("/employee/requests", json=REQUEST_PAYLOAD, headers=it_hdrs)
    assert resp.status_code == 201  # route is open to all authenticated users


def test_unauthenticated_cannot_request(client, db):
    resp = client.post("/employee/requests", json=REQUEST_PAYLOAD)
    assert resp.status_code == 401


# ── Approve Request ─────────────────────────────────────────────────────────

def test_it_admin_approves_request(client, db):
    it, emp, it_hdrs, emp_hdrs = setup_users(client, db)

    # Create an available asset
    asset_resp = client.post("/itadmin/assets", json=ASSET_PAYLOAD, headers=it_hdrs)
    asset_id = asset_resp.json()["id"]

    # Employee requests
    req_resp = client.post("/employee/requests", json=REQUEST_PAYLOAD, headers=emp_hdrs)
    request_id = req_resp.json()["id"]

    # IT Admin approves and assigns specific asset
    approve_resp = client.post(
        f"/itadmin/requests/{request_id}/approve",
        json={"asset_id": asset_id},
        headers=it_hdrs,
    )
    assert approve_resp.status_code == 200
    data = approve_resp.json()
    assert data["status"] == "APPROVED"
    assert data["approved_by"] == it.id


def test_approve_request_auto_assigns_asset(client, db):
    it, emp, it_hdrs, emp_hdrs = setup_users(client, db)
    asset_resp = client.post("/itadmin/assets", json=ASSET_PAYLOAD, headers=it_hdrs)
    asset_id = asset_resp.json()["id"]
    req_resp = client.post("/employee/requests", json=REQUEST_PAYLOAD, headers=emp_hdrs)
    request_id = req_resp.json()["id"]

    client.post(f"/itadmin/requests/{request_id}/approve",
                json={"asset_id": asset_id}, headers=it_hdrs)

    # Asset should now be ASSIGNED
    asset_check = client.get(f"/itadmin/assets/{asset_id}", headers=it_hdrs)
    assert asset_check.json()["status"] == "ASSIGNED"

    # Employee should see it in their assets
    emp_assets = client.get("/employee/my-assets", headers=emp_hdrs)
    assert len(emp_assets.json()) == 1


def test_cannot_approve_with_wrong_asset_type(client, db):
    it, emp, it_hdrs, emp_hdrs = setup_users(client, db)
    # Create a MONITOR asset, but employee requested a LAPTOP
    monitor_resp = client.post("/itadmin/assets",
                               json={**ASSET_PAYLOAD, "asset_tag": "MON-001", "asset_type": "MONITOR"},
                               headers=it_hdrs)
    monitor_id = monitor_resp.json()["id"]
    req_resp = client.post("/employee/requests", json=REQUEST_PAYLOAD, headers=emp_hdrs)
    request_id = req_resp.json()["id"]

    resp = client.post(f"/itadmin/requests/{request_id}/approve",
                       json={"asset_id": monitor_id}, headers=it_hdrs)
    assert resp.status_code == 400
    assert "mismatch" in resp.json()["detail"]


def test_cannot_approve_already_approved_request(client, db):
    it, emp, it_hdrs, emp_hdrs = setup_users(client, db)
    asset_resp = client.post("/itadmin/assets", json=ASSET_PAYLOAD, headers=it_hdrs)
    asset_id = asset_resp.json()["id"]
    req_resp = client.post("/employee/requests", json=REQUEST_PAYLOAD, headers=emp_hdrs)
    request_id = req_resp.json()["id"]

    client.post(f"/itadmin/requests/{request_id}/approve",
                json={"asset_id": asset_id}, headers=it_hdrs)

    # Try approving again
    asset2_resp = client.post("/itadmin/assets",
                              json={**ASSET_PAYLOAD, "asset_tag": "LT-002"}, headers=it_hdrs)
    resp = client.post(f"/itadmin/requests/{request_id}/approve",
                       json={"asset_id": asset2_resp.json()["id"]}, headers=it_hdrs)
    assert resp.status_code == 400


def test_employee_cannot_approve_request(client, db):
    it, emp, it_hdrs, emp_hdrs = setup_users(client, db)
    req_resp = client.post("/employee/requests", json=REQUEST_PAYLOAD, headers=emp_hdrs)
    request_id = req_resp.json()["id"]
    resp = client.post(f"/itadmin/requests/{request_id}/approve",
                       json={"asset_id": 1}, headers=emp_hdrs)
    assert resp.status_code == 403


# ── Reject Request ──────────────────────────────────────────────────────────

def test_it_admin_rejects_request(client, db):
    it, emp, it_hdrs, emp_hdrs = setup_users(client, db)
    req_resp = client.post("/employee/requests", json=REQUEST_PAYLOAD, headers=emp_hdrs)
    request_id = req_resp.json()["id"]

    resp = client.post(
        f"/itadmin/requests/{request_id}/reject",
        json={"rejection_reason": "No stock available"},
        headers=it_hdrs,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "REJECTED"
    assert data["rejection_reason"] == "No stock available"


def test_cannot_reject_already_rejected_request(client, db):
    it, emp, it_hdrs, emp_hdrs = setup_users(client, db)
    req_resp = client.post("/employee/requests", json=REQUEST_PAYLOAD, headers=emp_hdrs)
    request_id = req_resp.json()["id"]

    client.post(f"/itadmin/requests/{request_id}/reject",
                json={"rejection_reason": "No budget"}, headers=it_hdrs)

    resp = client.post(f"/itadmin/requests/{request_id}/reject",
                       json={}, headers=it_hdrs)
    assert resp.status_code == 400


# ── Employee Views Requests ─────────────────────────────────────────────────

def test_employee_views_own_requests(client, db):
    it, emp, it_hdrs, emp_hdrs = setup_users(client, db)
    client.post("/employee/requests", json=REQUEST_PAYLOAD, headers=emp_hdrs)
    client.post("/employee/requests",
                json={"asset_type": "MONITOR", "reason": "Eye strain"}, headers=emp_hdrs)

    resp = client.get("/employee/requests", headers=emp_hdrs)
    assert resp.status_code == 200
    assert resp.json()["total"] == 2


def test_it_admin_sees_all_requests(client, db):
    it, emp, it_hdrs, emp_hdrs = setup_users(client, db)
    emp2 = make_user(db, name="Emp2", email="emp2@test.com", role=UserRole.EMPLOYEE)
    emp2_hdrs = auth_headers(client, "emp2@test.com")

    client.post("/employee/requests", json=REQUEST_PAYLOAD, headers=emp_hdrs)
    client.post("/employee/requests", json=REQUEST_PAYLOAD, headers=emp2_hdrs)

    resp = client.get("/itadmin/requests", headers=it_hdrs)
    assert resp.json()["total"] == 2


def test_it_admin_sees_pending_requests(client, db):
    it, emp, it_hdrs, emp_hdrs = setup_users(client, db)
    asset_resp = client.post("/itadmin/assets", json=ASSET_PAYLOAD, headers=it_hdrs)
    asset_id = asset_resp.json()["id"]

    req1 = client.post("/employee/requests", json=REQUEST_PAYLOAD, headers=emp_hdrs).json()["id"]
    client.post("/employee/requests",
                json={"asset_type": "MONITOR", "reason": "x"}, headers=emp_hdrs)

    # Approve req1
    client.post(f"/itadmin/requests/{req1}/approve",
                json={"asset_id": asset_id}, headers=it_hdrs)

    pending = client.get("/itadmin/requests/pending", headers=it_hdrs)
    assert pending.json()["total"] == 1
