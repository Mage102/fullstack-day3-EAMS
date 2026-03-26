from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies.rbac import get_current_user
from app.models.user import User
from app.services.assignment_service import AssignmentService
from app.services.request_service import RequestService
from app.schemas.assignment_schema import AssignmentOut
from app.schemas.request_schema import AssetRequestCreate, AssetRequestOut
from app.core.pagination import PaginationParams, PaginatedResponse

router = APIRouter(
    prefix="/employee",
    tags=["Employee"],
)


@router.get("/my-assets", response_model=list[AssignmentOut])
def view_my_assets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return AssignmentService(db).get_user_assignments(current_user.id)


@router.post("/requests", response_model=AssetRequestOut, status_code=201)
def request_asset(
    data: AssetRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return RequestService(db).create_request(current_user.id, data)


@router.get("/requests", response_model=PaginatedResponse[AssetRequestOut])
def view_my_requests(
    page: int = 1,
    size: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return RequestService(db).list_my_requests(current_user.id, PaginationParams(page=page, size=size))
