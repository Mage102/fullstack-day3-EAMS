from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.asset_assignment import AssetAssignment
from app.schemas.assignment_schema import AssignmentCreate


class AssignmentRepo:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, assignment_id: int) -> Optional[AssetAssignment]:
        return self.db.query(AssetAssignment).filter(
            AssetAssignment.id == assignment_id
        ).first()

    def get_active_by_asset(self, asset_id: int) -> Optional[AssetAssignment]:
        return self.db.query(AssetAssignment).filter(
            AssetAssignment.asset_id == asset_id,
            AssetAssignment.is_active == True
        ).first()

    def get_active_by_user(self, user_id: int) -> List[AssetAssignment]:
        return self.db.query(AssetAssignment).filter(
            AssetAssignment.user_id == user_id,
            AssetAssignment.is_active == True
        ).all()

    def get_all_by_user(self, user_id: int) -> List[AssetAssignment]:
        return self.db.query(AssetAssignment).filter(
            AssetAssignment.user_id == user_id
        ).all()

    def get_all(self, skip: int = 0, limit: int = 20) -> List[AssetAssignment]:
        return self.db.query(AssetAssignment).offset(skip).limit(limit).all()

    def get_total(self) -> int:
        return self.db.query(AssetAssignment).count()

    def create(self, asset_id: int, user_id: int, assigned_by: int) -> AssetAssignment:
        assignment = AssetAssignment(
            asset_id=asset_id,
            user_id=user_id,
            assigned_by=assigned_by,
        )
        self.db.add(assignment)
        self.db.commit()
        self.db.refresh(assignment)
        return assignment

    def return_asset(self, assignment: AssetAssignment, condition: Optional[str] = None) -> AssetAssignment:
        assignment.returned_date = datetime.utcnow()
        assignment.condition_on_return = condition
        assignment.is_active = False
        self.db.commit()
        self.db.refresh(assignment)
        return assignment
