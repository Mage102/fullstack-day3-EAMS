from typing import Optional
from pydantic import BaseModel
from datetime import datetime


class AssignmentCreate(BaseModel):
    asset_id: int
    user_id: int


class AssignmentReturn(BaseModel):
    condition_on_return: Optional[str] = None


class AssignmentOut(BaseModel):
    id: int
    asset_id: int
    user_id: int
    assigned_date: datetime
    returned_date: Optional[datetime]
    condition_on_return: Optional[str]
    is_active: bool
    assigned_by: Optional[int]

    model_config = {"from_attributes": True}
