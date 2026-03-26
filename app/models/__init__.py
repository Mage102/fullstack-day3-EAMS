# expose all models for SQLAlchemy metadata registration
from app.models.user import User, UserRole
from app.models.department import Department
from app.models.asset import Asset, AssetType, AssetStatus
from app.models.asset_assignment import AssetAssignment
from app.models.asset_request import AssetRequest, RequestStatus
from app.models.audit_maintenance import AuditLog, MaintenanceRecord
