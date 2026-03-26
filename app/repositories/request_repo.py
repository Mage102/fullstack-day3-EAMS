from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.asset_request import AssetRequest, RequestStatus
from app.schemas.request_schema import AssetRequestCreate


class RequestRepo:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, request_id: int) -> Optional[AssetRequest]:
        return self.db.query(AssetRequest).filter(AssetRequest.id == request_id).first()

    def get_all(self, skip: int = 0, limit: int = 20) -> List[AssetRequest]:
        return self.db.query(AssetRequest).offset(skip).limit(limit).all()

    def get_total(self) -> int:
        return self.db.query(AssetRequest).count()

    def get_by_employee(self, employee_id: int, skip: int = 0, limit: int = 20) -> List[AssetRequest]:
        return self.db.query(AssetRequest).filter(
            AssetRequest.employee_id == employee_id
        ).offset(skip).limit(limit).all()

    def get_employee_total(self, employee_id: int) -> int:
        return self.db.query(AssetRequest).filter(
            AssetRequest.employee_id == employee_id
        ).count()

    def get_pending(self, skip: int = 0, limit: int = 20) -> List[AssetRequest]:
        return self.db.query(AssetRequest).filter(
            AssetRequest.status == RequestStatus.PENDING
        ).offset(skip).limit(limit).all()

    def get_pending_total(self) -> int:
        return self.db.query(AssetRequest).filter(
            AssetRequest.status == RequestStatus.PENDING
        ).count()

    def create(self, employee_id: int, data: AssetRequestCreate) -> AssetRequest:
        req = AssetRequest(
            employee_id=employee_id,
            asset_type=data.asset_type,
            reason=data.reason,
        )
        self.db.add(req)
        self.db.commit()
        self.db.refresh(req)
        return req

    def update_status(
        self,
        request: AssetRequest,
        status: RequestStatus,
        approved_by: Optional[int] = None,
        rejection_reason: Optional[str] = None,
    ) -> AssetRequest:
        request.status = status
        if approved_by:
            request.approved_by = approved_by
        if rejection_reason:
            request.rejection_reason = rejection_reason
        self.db.commit()
        self.db.refresh(request)
        return request
