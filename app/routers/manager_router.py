from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies.rbac import require_roles, get_current_user
from app.models.user import User, UserRole
from app.services.asset_service import AssetService
from app.schemas.asset_schema import AssetOut
from app.core.pagination import PaginationParams, PaginatedResponse

router = APIRouter(
    prefix="/manager",
    tags=["Manager"],
    dependencies=[Depends(require_roles(UserRole.SUPERADMIN, UserRole.IT_ADMIN, UserRole.MANAGER))],
)


@router.get("/departments/{dept_id}/assets", response_model=PaginatedResponse[AssetOut])
def view_department_assets(
    dept_id: int,
    page: int = 1,
    size: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Managers can only view assets for their own department
    if current_user.role == UserRole.MANAGER and current_user.department_id != dept_id:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="You can only view your own department's assets")
    return AssetService(db).list_department_assets(dept_id, PaginationParams(page=page, size=size))
