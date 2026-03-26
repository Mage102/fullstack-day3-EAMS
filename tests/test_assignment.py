"""
Tests for asset assignments:
  - Assign asset to user
  - Assign already-assigned asset (should fail)
  - Return asset
  - Asset status transitions (AVAILABLE → ASSIGNED → AVAILABLE)
"""
import pytest
from tests.conftest import make_user, make_department, auth_headers
from app.models.user import UserRole


ASSET_PAYLOAD = {
    "asset_tag": "LT-001",
    "asset_type": "LAPTOP",
    "brand": "Dell",
    "model": "XPS 15",
}


def setup_it_and_employee(client, db):
    it = make_user(db, name="IT Admin", email="it@test.com", role=UserRole.IT_ADMIN)
    emp = make_user(db, name="Employee", email="emp@test.com", role=UserRole.EMPLOYEE)
    it_hdrs = auth_headers(client, "it@test.com")
    return it, emp, it_hdrs


def create_asset(client, headers, payload=None):
    p = payload or ASSET_PAYLOAD
    resp = client.post("/itadmin/assets", json=p, headers=headers)
    assert resp.status_code == 201
    return resp.json()["id"]


# ── Assign Asset ────────────────────────────────────────────────────────────

def test_assign_asset_success(client, db):
    it, emp, it_hdrs = setup_it_and_employee(client, db)
    asset_id = create_asset(client, it_hdrs)

    resp = client.post("/itadmin/assignments",
                       json={"asset_id": asset_id, "user_id": emp.id},
                       headers=it_hdrs)
    assert resp.status_code == 201
    data = resp.json()
    assert data["asset_id"] == asset_id
    assert data["user_id"] == emp.id
    assert data["is_active"] is True
    assert data["returned_date"] is None


def test_assign_asset_status_becomes_assigned(client, db):
    it, emp, it_hdrs = setup_it_and_employee(client, db)
    asset_id = create_asset(client, it_hdrs)

    client.post("/itadmin/assignments",
                json={"asset_id": asset_id, "user_id": emp.id},
                headers=it_hdrs)

    # Check asset status changed
    asset_resp = client.get(f"/itadmin/assets/{asset_id}", headers=it_hdrs)
    assert asset_resp.json()["status"] == "ASSIGNED"


def test_assign_already_assigned_asset(client, db):
    it, emp, it_hdrs = setup_it_and_employee(client, db)
    emp2 = make_user(db, name="Employee2", email="emp2@test.com", role=UserRole.EMPLOYEE)
    asset_id = create_asset(client, it_hdrs)

    # First assignment
    client.post("/itadmin/assignments",
                json={"asset_id": asset_id, "user_id": emp.id},
                headers=it_hdrs)

    # Second assignment to different user — should fail
    resp = client.post("/itadmin/assignments",
                       json={"asset_id": asset_id, "user_id": emp2.id},
                       headers=it_hdrs)
    assert resp.status_code == 400
    # Either "not available" (status check) or "active assignment" are both correct 400 responses
    assert resp.json()["detail"] is not None


def test_assign_nonexistent_asset(client, db):
    it, emp, it_hdrs = setup_it_and_employee(client, db)
    resp = client.post("/itadmin/assignments",
                       json={"asset_id": 9999, "user_id": emp.id},
                       headers=it_hdrs)
    assert resp.status_code == 404


def test_assign_nonexistent_user(client, db):
    it, emp, it_hdrs = setup_it_and_employee(client, db)
    asset_id = create_asset(client, it_hdrs)
    resp = client.post("/itadmin/assignments",
                       json={"asset_id": asset_id, "user_id": 9999},
                       headers=it_hdrs)
    assert resp.status_code == 404


def test_employee_cannot_assign_asset(client, db):
    it, emp, it_hdrs = setup_it_and_employee(client, db)
    asset_id = create_asset(client, it_hdrs)
    emp_hdrs = auth_headers(client, "emp@test.com")
    resp = client.post("/itadmin/assignments",
                       json={"asset_id": asset_id, "user_id": emp.id},
                       headers=emp_hdrs)
    assert resp.status_code == 403


# ── Return Asset ────────────────────────────────────────────────────────────

def test_return_asset_success(client, db):
    it, emp, it_hdrs = setup_it_and_employee(client, db)
    asset_id = create_asset(client, it_hdrs)

    assign_resp = client.post("/itadmin/assignments",
                              json={"asset_id": asset_id, "user_id": emp.id},
                              headers=it_hdrs)
    assignment_id = assign_resp.json()["id"]

    ret_resp = client.post(f"/itadmin/assignments/{assignment_id}/return",
                           json={"condition_on_return": "Good condition"},
                           headers=it_hdrs)
    assert ret_resp.status_code == 200
    data = ret_resp.json()
    assert data["is_active"] is False
    assert data["returned_date"] is not None
    assert data["condition_on_return"] == "Good condition"


def test_return_asset_status_becomes_available(client, db):
    it, emp, it_hdrs = setup_it_and_employee(client, db)
    asset_id = create_asset(client, it_hdrs)

    assign_resp = client.post("/itadmin/assignments",
                              json={"asset_id": asset_id, "user_id": emp.id},
                              headers=it_hdrs)
    assignment_id = assign_resp.json()["id"]

    client.post(f"/itadmin/assignments/{assignment_id}/return",
                json={}, headers=it_hdrs)

    # Asset status must go back to AVAILABLE
    asset_resp = client.get(f"/itadmin/assets/{asset_id}", headers=it_hdrs)
    assert asset_resp.json()["status"] == "AVAILABLE"


def test_return_already_returned_asset(client, db):
    it, emp, it_hdrs = setup_it_and_employee(client, db)
    asset_id = create_asset(client, it_hdrs)

    assign_resp = client.post("/itadmin/assignments",
                              json={"asset_id": asset_id, "user_id": emp.id},
                              headers=it_hdrs)
    assignment_id = assign_resp.json()["id"]

    client.post(f"/itadmin/assignments/{assignment_id}/return", json={}, headers=it_hdrs)

    # Try returning again
    resp = client.post(f"/itadmin/assignments/{assignment_id}/return",
                       json={}, headers=it_hdrs)
    assert resp.status_code == 400
    assert "already been returned" in resp.json()["detail"]


def test_reassign_after_return(client, db):
    """After return, the same asset can be assigned again."""
    it, emp, it_hdrs = setup_it_and_employee(client, db)
    emp2 = make_user(db, name="Emp2", email="emp2@test.com", role=UserRole.EMPLOYEE)
    asset_id = create_asset(client, it_hdrs)

    assign_resp = client.post("/itadmin/assignments",
                              json={"asset_id": asset_id, "user_id": emp.id},
                              headers=it_hdrs)
    assignment_id = assign_resp.json()["id"]
    client.post(f"/itadmin/assignments/{assignment_id}/return", json={}, headers=it_hdrs)

    # Re-assign to another user
    re_resp = client.post("/itadmin/assignments",
                          json={"asset_id": asset_id, "user_id": emp2.id},
                          headers=it_hdrs)
    assert re_resp.status_code == 201
    assert re_resp.json()["is_active"] is True


# ── Employee views own assets ───────────────────────────────────────────────

def test_employee_view_own_assets(client, db):
    it, emp, it_hdrs = setup_it_and_employee(client, db)
    asset_id = create_asset(client, it_hdrs)
    client.post("/itadmin/assignments",
                json={"asset_id": asset_id, "user_id": emp.id},
                headers=it_hdrs)

    emp_hdrs = auth_headers(client, "emp@test.com")
    resp = client.get("/employee/my-assets", headers=emp_hdrs)
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["asset_id"] == asset_id
