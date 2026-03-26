"""
Run this once to create the first SuperAdmin user and sample data.
Usage: python seed.py
"""
import sys
import os

sys.path.append(os.path.dirname(__file__))

from app.database.session import SessionLocal
from app.database.base import Base
from app.database.session import engine
from app.models import user, department, asset, asset_assignment, asset_request, audit_maintenance  # noqa
from app.models.user import User, UserRole
from app.models.department import Department
from app.models.asset import Asset, AssetType, AssetStatus
from app.core.security import hash_password
from datetime import date

Base.metadata.create_all(bind=engine)
db = SessionLocal()

print("Seeding database...")

# ── Departments ─────────────────────────────────────────────────────────────
it_dept    = Department(name="IT Department")
hr_dept    = Department(name="HR Department")
sales_dept = Department(name="Sales Department")
db.add_all([it_dept, hr_dept, sales_dept])
db.flush()

# ── Users ───────────────────────────────────────────────────────────────────
superadmin = User(
    name="Super Admin",
    email="superadmin@company.com",
    password=hash_password("superadmin123"),
    role=UserRole.SUPERADMIN,
)
it_admin = User(
    name="IT Admin",
    email="itadmin@company.com",
    password=hash_password("itadmin123"),
    role=UserRole.IT_ADMIN,
    department_id=it_dept.id,
)
manager = User(
    name="HR Manager",
    email="manager@company.com",
    password=hash_password("manager123"),
    role=UserRole.MANAGER,
    department_id=hr_dept.id,
)
employee1 = User(
    name="John Doe",
    email="john@company.com",
    password=hash_password("employee123"),
    role=UserRole.EMPLOYEE,
    department_id=hr_dept.id,
)
employee2 = User(
    name="Jane Smith",
    email="jane@company.com",
    password=hash_password("employee123"),
    role=UserRole.EMPLOYEE,
    department_id=sales_dept.id,
)
db.add_all([superadmin, it_admin, manager, employee1, employee2])
db.flush()

# Set department managers
hr_dept.manager_id = manager.id

# ── Assets ───────────────────────────────────────────────────────────────────
assets = [
    Asset(asset_tag="LT-001", asset_type=AssetType.LAPTOP, brand="Dell",
          model="Latitude 5520", purchase_date=date(2023, 1, 15),
          status=AssetStatus.AVAILABLE, department_id=it_dept.id),
    Asset(asset_tag="LT-002", asset_type=AssetType.LAPTOP, brand="HP",
          model="EliteBook 840", purchase_date=date(2023, 3, 10),
          status=AssetStatus.AVAILABLE, department_id=hr_dept.id),
    Asset(asset_tag="MON-001", asset_type=AssetType.MONITOR, brand="LG",
          model="27UK850", purchase_date=date(2022, 6, 20),
          status=AssetStatus.AVAILABLE, department_id=it_dept.id),
    Asset(asset_tag="MOB-001", asset_type=AssetType.MOBILE_DEVICE, brand="Samsung",
          model="Galaxy S24", purchase_date=date(2024, 1, 1),
          status=AssetStatus.AVAILABLE, department_id=sales_dept.id),
    Asset(asset_tag="LIC-001", asset_type=AssetType.SOFTWARE_LICENSE, brand="Microsoft",
          model="Office 365", purchase_date=date(2024, 1, 1),
          status=AssetStatus.AVAILABLE, department_id=it_dept.id),
]
db.add_all(assets)
db.commit()
db.close()

print("\n✅ Seed complete! Login credentials:")
print("  SuperAdmin  → superadmin@company.com / superadmin123")
print("  IT Admin    → itadmin@company.com    / itadmin123")
print("  Manager     → manager@company.com    / manager123")
print("  Employee 1  → john@company.com       / employee123")
print("  Employee 2  → jane@company.com       / employee123")
print("\nRun: uvicorn app.main:app --reload")
print("Docs: http://127.0.0.1:8000/docs")
