from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.repositories.request_repo import RequestRepo
from app.repositories.asset_repo import AssetRepo
from app.models.asset_request import RequestStatus
from app.models.asset import AssetStatus
from app.services.assignment_service import AssignmentService
from app.schemas.request_schema import (
    AssetRequestCreate, AssetRequestApprove, AssetRequestReject, AssetRequestOut
)
from app.schemas.assignment_schema import AssignmentCreate
from app.core.pagination import PaginationParams, PaginatedResponse


class RequestService:
    def __init__(self, db: Session):
        self.request_repo = RequestRepo(db)
        self.asset_repo = AssetRepo(db)
        self.assignment_service = AssignmentService(db)

    def create_request(self, employee_id: int, data: AssetRequestCreate) -> AssetRequestOut:
        req = self.request_repo.create(employee_id, data)
        return AssetRequestOut.model_validate(req)

    def approve_request(self, request_id: int, data: AssetRequestApprove, approver_id: int) -> AssetRequestOut:
        req = self.request_repo.get_by_id(request_id)
        if not req:
            raise HTTPException(status_code=404, detail="Request not found")
        if req.status != RequestStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Request is already {req.status}",
            )

        # Validate the asset being assigned matches requested type
        asset = self.asset_repo.get_by_id(data.asset_id)
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        if asset.asset_type != req.asset_type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Asset type mismatch. Request is for {req.asset_type}, but asset is {asset.asset_type}",
            )
        if asset.status != AssetStatus.AVAILABLE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected asset is not available",
            )

        # Assign the asset to the employee
        self.assignment_service.assign_asset(
            AssignmentCreate(asset_id=data.asset_id, user_id=req.employee_id),
            assigned_by=approver_id,
        )

        # Update request status
        updated = self.request_repo.update_status(req, RequestStatus.APPROVED, approved_by=approver_id)
        return AssetRequestOut.model_validate(updated)

    def reject_request(self, request_id: int, data: AssetRequestReject, approver_id: int) -> AssetRequestOut:
        req = self.request_repo.get_by_id(request_id)
        if not req:
            raise HTTPException(status_code=404, detail="Request not found")
        if req.status != RequestStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Request is already {req.status}",
            )
        updated = self.request_repo.update_status(
            req, RequestStatus.REJECTED,
            approved_by=approver_id,
            rejection_reason=data.rejection_reason,
        )
        return AssetRequestOut.model_validate(updated)

    def list_all(self, params: PaginationParams) -> PaginatedResponse[AssetRequestOut]:
        items = self.request_repo.get_all(skip=params.offset, limit=params.size)
        total = self.request_repo.get_total()
        return PaginatedResponse.create(
            items=[AssetRequestOut.model_validate(r) for r in items],
            total=total,
            params=params,
        )

    def list_pending(self, params: PaginationParams) -> PaginatedResponse[AssetRequestOut]:
        items = self.request_repo.get_pending(skip=params.offset, limit=params.size)
        total = self.request_repo.get_pending_total()
        return PaginatedResponse.create(
            items=[AssetRequestOut.model_validate(r) for r in items],
            total=total,
            params=params,
        )

    def list_my_requests(self, employee_id: int, params: PaginationParams) -> PaginatedResponse[AssetRequestOut]:
        items = self.request_repo.get_by_employee(employee_id, skip=params.offset, limit=params.size)
        total = self.request_repo.get_employee_total(employee_id)
        return PaginatedResponse.create(
            items=[AssetRequestOut.model_validate(r) for r in items],
            total=total,
            params=params,
        )
