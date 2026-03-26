from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.repositories.assignment_repo import AssignmentRepo
from app.repositories.asset_repo import AssetRepo
from app.repositories.user_repo import UserRepo
from app.models.asset import AssetStatus
from app.schemas.assignment_schema import AssignmentCreate, AssignmentReturn, AssignmentOut
from app.core.pagination import PaginationParams, PaginatedResponse


class AssignmentService:
    def __init__(self, db: Session):
        self.assignment_repo = AssignmentRepo(db)
        self.asset_repo = AssetRepo(db)
        self.user_repo = UserRepo(db)

    def assign_asset(self, data: AssignmentCreate, assigned_by: int) -> AssignmentOut:
        # Validate asset exists and is available
        asset = self.asset_repo.get_by_id(data.asset_id)
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        if asset.status != AssetStatus.AVAILABLE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Asset is not available. Current status: {asset.status}",
            )

        # Validate user exists
        user = self.user_repo.get_by_id(data.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Check no active assignment already exists
        existing = self.assignment_repo.get_active_by_asset(data.asset_id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Asset already has an active assignment",
            )

        # Create assignment and update asset status
        assignment = self.assignment_repo.create(data.asset_id, data.user_id, assigned_by)
        self.asset_repo.update_status(asset, AssetStatus.ASSIGNED)
        return AssignmentOut.model_validate(assignment)

    def return_asset(self, assignment_id: int, data: AssignmentReturn) -> AssignmentOut:
        assignment = self.assignment_repo.get_by_id(assignment_id)
        if not assignment:
            raise HTTPException(status_code=404, detail="Assignment not found")
        if not assignment.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Asset has already been returned",
            )

        # Return asset and update status to AVAILABLE
        updated = self.assignment_repo.return_asset(assignment, data.condition_on_return)
        self.asset_repo.update_status(assignment.asset, AssetStatus.AVAILABLE)
        return AssignmentOut.model_validate(updated)

    def get_user_assignments(self, user_id: int) -> list[AssignmentOut]:
        assignments = self.assignment_repo.get_active_by_user(user_id)
        return [AssignmentOut.model_validate(a) for a in assignments]

    def list_all(self, params: PaginationParams) -> PaginatedResponse[AssignmentOut]:
        items = self.assignment_repo.get_all(skip=params.offset, limit=params.size)
        total = self.assignment_repo.get_total()
        return PaginatedResponse.create(
            items=[AssignmentOut.model_validate(a) for a in items],
            total=total,
            params=params,
        )
