"""
Tests for authentication:
  - Successful login
  - Wrong password
  - Non-existent user
  - Token structure validation
"""
import pytest
from tests.conftest import make_user, auth_headers
from app.models.user import UserRole


def test_login_success(client, db):
    make_user(db, email="admin@test.com", password="secret123", role=UserRole.IT_ADMIN)
    resp = client.post("/auth/login", json={"email": "admin@test.com", "password": "secret123"})
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "admin@test.com"
    assert data["user"]["role"] == "IT_ADMIN"


def test_login_wrong_password(client, db):
    make_user(db, email="user@test.com", password="correctpass")
    resp = client.post("/auth/login", json={"email": "user@test.com", "password": "wrongpass"})
    assert resp.status_code == 401
    assert "Invalid" in resp.json()["detail"]


def test_login_nonexistent_user(client, db):
    resp = client.post("/auth/login", json={"email": "ghost@test.com", "password": "pass123"})
    assert resp.status_code == 401


def test_login_missing_fields(client, db):
    resp = client.post("/auth/login", json={"email": "user@test.com"})
    assert resp.status_code == 422


def test_protected_route_without_token(client, db):
    resp = client.get("/itadmin/assets")
    assert resp.status_code == 401


def test_protected_route_with_valid_token(client, db):
    make_user(db, email="itadmin@test.com", role=UserRole.IT_ADMIN)
    headers = auth_headers(client, "itadmin@test.com")
    resp = client.get("/itadmin/assets", headers=headers)
    assert resp.status_code == 200


def test_role_enforcement_employee_cannot_access_itadmin(client, db):
    make_user(db, email="emp@test.com", role=UserRole.EMPLOYEE)
    headers = auth_headers(client, "emp@test.com")
    resp = client.get("/itadmin/assets", headers=headers)
    assert resp.status_code == 403


def test_superadmin_can_access_all_routes(client, db):
    make_user(db, email="super@test.com", role=UserRole.SUPERADMIN)
    headers = auth_headers(client, "super@test.com")
    assert client.get("/superadmin/users", headers=headers).status_code == 200
    assert client.get("/itadmin/assets", headers=headers).status_code == 200
