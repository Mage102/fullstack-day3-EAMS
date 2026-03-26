from typing import Optional
from pydantic import BaseModel
from datetime import datetime
from app.models.asset import AssetType
from app.models.asset_request import RequestStatus


class AssetRequestCreate(BaseModel):
    asset_type: AssetType
    reason: Optional[str] = None


class AssetRequestApprove(BaseModel):
    asset_id: int  # IT Admin assigns specific asset when approving


class AssetRequestReject(BaseModel):
    rejection_reason: Optional[str] = None


class AssetRequestOut(BaseModel):
    id: int
    employee_id: int
    asset_type: AssetType
    reason: Optional[str]
    status: RequestStatus
    approved_by: Optional[int]
    rejection_reason: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
