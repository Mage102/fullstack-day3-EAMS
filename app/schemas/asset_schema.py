from typing import Optional
from pydantic import BaseModel
from datetime import datetime, date
from app.models.asset import AssetType, AssetStatus


class AssetCreate(BaseModel):
    asset_tag: str
    asset_type: AssetType
    brand: Optional[str] = None
    model: Optional[str] = None
    purchase_date: Optional[date] = None
    department_id: Optional[int] = None


class AssetUpdate(BaseModel):
    brand: Optional[str] = None
    model: Optional[str] = None
    purchase_date: Optional[date] = None
    status: Optional[AssetStatus] = None
    department_id: Optional[int] = None


class AssetOut(BaseModel):
    id: int
    asset_tag: str
    asset_type: AssetType
    brand: Optional[str]
    model: Optional[str]
    purchase_date: Optional[date]
    status: AssetStatus
    department_id: Optional[int]
    created_at: datetime

    model_config = {"from_attributes": True}


class AssetFilter(BaseModel):
    status: Optional[AssetStatus] = None
    asset_type: Optional[AssetType] = None
    department_id: Optional[int] = None
    search: Optional[str] = None
