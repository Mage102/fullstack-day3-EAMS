import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models import user, department, asset, asset_assignment, asset_request, audit_maintenance  # noqa
from app.core.security import hash_password
from app.models.user import User, UserRole
from app.models.department import Department

# Use an in-memory SQLite DB for tests
TEST_DATABASE_URL = "sqlite:///./test_eams.db"

engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


def make_user(db, name="Test User", email="test@test.com", password="pass123",
              role=UserRole.EMPLOYEE, dept_id=None):
    u = User(name=name, email=email, password=hash_password(password),
             role=role, department_id=dept_id)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def make_department(db, name="IT Department"):
    d = Department(name=name)
    db.add(d)
    db.commit()
    db.refresh(d)
    return d


def get_token(client, email, password="pass123"):
    resp = client.post("/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def auth_headers(client, email, password="pass123"):
    return {"Authorization": f"Bearer {get_token(client, email, password)}"}
