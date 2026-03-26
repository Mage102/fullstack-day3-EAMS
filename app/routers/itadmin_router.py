from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional

from app.database.session import get_db
from app.dependencies.rbac import require_roles, get_current_user
from app.models.user import User, UserRole
from app.models.asset import AssetType, AssetStatus
from app.services.asset_service import AssetService
from app.services.assignment_service import AssignmentService
from app.services.request_service import RequestService
from app.schemas.asset_schema import AssetCreate, AssetUpdate, AssetFilter, AssetOut
from app.schemas.assignment_schema import AssignmentCreate, AssignmentReturn, AssignmentOut
from app.schemas.request_schema import AssetRequestApprove, AssetRequestReject, AssetRequestOut
from app.core.pagination import PaginationParams, PaginatedResponse

router = APIRouter(
    prefix="/itadmin",
    tags=["IT Admin"],
    dependencies=[Depends(require_roles(UserRole.SUPERADMIN, UserRole.IT_ADMIN))],
)


# ── Assets ─────────────────────────────────────────────────────────────────

@router.post("/assets", response_model=AssetOut, status_code=201)
def create_asset(data: AssetCreate, db: Session = Depends(get_db)):
    return AssetService(db).create_asset(data)


@router.get("/assets", response_model=PaginatedResponse[AssetOut])
def list_assets(
    page: int = 1, size: int = 20,
    status: Optional[AssetStatus] = None,
    asset_type: Optional[AssetType] = None,
    department_id: Optional[int] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    filters = AssetFilter(status=status, asset_type=asset_type, department_id=department_id, search=search)
    return AssetService(db).list_assets(filters, PaginationParams(page=page, size=size))


@router.get("/assets/{asset_id}", response_model=AssetOut)
def get_asset(asset_id: int, db: Session = Depends(get_db)):
    return AssetService(db).get_asset(asset_id)


@router.put("/assets/{asset_id}", response_model=AssetOut)
def update_asset(asset_id: int, data: AssetUpdate, db: Session = Depends(get_db)):
    return AssetService(db).update_asset(asset_id, data)


# ── Department Assets ──────────────────────────────────────────────────────

@router.get("/departments/{dept_id}/assets", response_model=PaginatedResponse[AssetOut])
def list_department_assets(dept_id: int, page: int = 1, size: int = 20, db: Session = Depends(get_db)):
    return AssetService(db).list_department_assets(dept_id, PaginationParams(page=page, size=size))


# ── Assignments ────────────────────────────────────────────────────────────

@router.post("/assignments", response_model=AssignmentOut, status_code=201)
def assign_asset(
    data: AssignmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return AssignmentService(db).assign_asset(data, assigned_by=current_user.id)


@router.post("/assignments/{assignment_id}/return", response_model=AssignmentOut)
def return_asset(assignment_id: int, data: AssignmentReturn, db: Session = Depends(get_db)):
    return AssignmentService(db).return_asset(assignment_id, data)


@router.get("/assignments", response_model=PaginatedResponse[AssignmentOut])
def list_assignments(page: int = 1, size: int = 20, db: Session = Depends(get_db)):
    return AssignmentService(db).list_all(PaginationParams(page=page, size=size))


# ── Asset Requests ─────────────────────────────────────────────────────────

@router.get("/requests", response_model=PaginatedResponse[AssetRequestOut])
def list_all_requests(page: int = 1, size: int = 20, db: Session = Depends(get_db)):
    return RequestService(db).list_all(PaginationParams(page=page, size=size))


@router.get("/requests/pending", response_model=PaginatedResponse[AssetRequestOut])
def list_pending_requests(page: int = 1, size: int = 20, db: Session = Depends(get_db)):
    return RequestService(db).list_pending(PaginationParams(page=page, size=size))


@router.post("/requests/{request_id}/approve", response_model=AssetRequestOut)
def approve_request(
    request_id: int,
    data: AssetRequestApprove,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return RequestService(db).approve_request(request_id, data, approver_id=current_user.id)


@router.post("/requests/{request_id}/reject", response_model=AssetRequestOut)
def reject_request(
    request_id: int,
    data: AssetRequestReject,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return RequestService(db).reject_request(request_id, data, approver_id=current_user.id)
