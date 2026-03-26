import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, Enum, ForeignKey, DateTime, Boolean, Date
from sqlalchemy.orm import relationship

from app.database.base import Base


class AssetType(str, enum.Enum):
    LAPTOP = "LAPTOP"
    MOBILE_DEVICE = "MOBILE_DEVICE"
    MONITOR = "MONITOR"
    SOFTWARE_LICENSE = "SOFTWARE_LICENSE"
    COMPANY_VEHICLE = "COMPANY_VEHICLE"
    OTHER = "OTHER"


class AssetStatus(str, enum.Enum):
    AVAILABLE = "AVAILABLE"
    ASSIGNED = "ASSIGNED"
    MAINTENANCE = "MAINTENANCE"
    RETIRED = "RETIRED"


class Asset(Base):
    __tablename__ = "assets"

    id = Column(Integer, primary_key=True, index=True)
    asset_tag = Column(String(50), unique=True, nullable=False, index=True)
    asset_type = Column(Enum(AssetType), nullable=False)
    brand = Column(String(100), nullable=True)
    model = Column(String(100), nullable=True)
    purchase_date = Column(Date, nullable=True)
    status = Column(Enum(AssetStatus), nullable=False, default=AssetStatus.AVAILABLE)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    department = relationship("Department", back_populates="assets")
    assignments = relationship("AssetAssignment", back_populates="asset")
    maintenance_records = relationship("MaintenanceRecord", back_populates="asset")
    audit_logs = relationship("AuditLog", back_populates="asset")
