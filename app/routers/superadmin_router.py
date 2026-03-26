from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.database.session import get_db
from app.dependencies.rbac import require_roles
from app.models.user import User, UserRole
from app.repositories.user_repo import UserRepo
from app.repositories.department_repo import DepartmentRepo
from app.services.asset_service import AssetService
from app.schemas.user_schema import UserCreate, UserUpdate, UserOut
from app.schemas.department_schema import DepartmentCreate, DepartmentUpdate, DepartmentOut
from app.schemas.asset_schema import AssetCreate, AssetUpdate, AssetFilter, AssetOut
from app.models.asset import AssetType, AssetStatus
from app.core.pagination import PaginationParams, PaginatedResponse

router = APIRouter(
    prefix="/superadmin",
    tags=["SuperAdmin"],
    dependencies=[Depends(require_roles(UserRole.SUPERADMIN))],
)


# ── Users ──────────────────────────────────────────────────────────────────

@router.post("/users", response_model=UserOut, status_code=201)
def create_user(data: UserCreate, db: Session = Depends(get_db)):
    return UserOut.model_validate(UserRepo(db).create(data))


@router.get("/users", response_model=PaginatedResponse[UserOut])
def list_users(page: int = 1, size: int = 20, db: Session = Depends(get_db)):
    repo = UserRepo(db)
    params = PaginationParams(page=page, size=size)
    items = repo.get_all(skip=params.offset, limit=params.size)
    total = repo.get_total()
    return PaginatedResponse.create([UserOut.model_validate(u) for u in items], total, params)


@router.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: int, db: Session = Depends(get_db)):
    from fastapi import HTTPException
    user = UserRepo(db).get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserOut.model_validate(user)


@router.put("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, data: UserUpdate, db: Session = Depends(get_db)):
    from fastapi import HTTPException
    repo = UserRepo(db)
    user = repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserOut.model_validate(repo.update(user, data))


@router.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db)):
    from fastapi import HTTPException
    repo = UserRepo(db)
    user = repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    repo.soft_delete(user)
    return {"message": "User deleted"}


# ── Departments ────────────────────────────────────────────────────────────

@router.post("/departments", response_model=DepartmentOut, status_code=201)
def create_department(data: DepartmentCreate, db: Session = Depends(get_db)):
    return DepartmentOut.model_validate(DepartmentRepo(db).create(data))


@router.get("/departments", response_model=PaginatedResponse[DepartmentOut])
def list_departments(page: int = 1, size: int = 20, db: Session = Depends(get_db)):
    repo = DepartmentRepo(db)
    params = PaginationParams(page=page, size=size)
    items = repo.get_all(skip=params.offset, limit=params.size)
    total = repo.get_total()
    return PaginatedResponse.create([DepartmentOut.model_validate(d) for d in items], total, params)


@router.put("/departments/{dept_id}", response_model=DepartmentOut)
def update_department(dept_id: int, data: DepartmentUpdate, db: Session = Depends(get_db)):
    from fastapi import HTTPException
    repo = DepartmentRepo(db)
    dept = repo.get_by_id(dept_id)
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    return DepartmentOut.model_validate(repo.update(dept, data))


@router.delete("/departments/{dept_id}")
def delete_department(dept_id: int, db: Session = Depends(get_db)):
    from fastapi import HTTPException
    repo = DepartmentRepo(db)
    dept = repo.get_by_id(dept_id)
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    repo.soft_delete(dept)
    return {"message": "Department deleted"}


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


@router.put("/assets/{asset_id}", response_model=AssetOut)
def update_asset(asset_id: int, data: AssetUpdate, db: Session = Depends(get_db)):
    return AssetService(db).update_asset(asset_id, data)


@router.delete("/assets/{asset_id}")
def delete_asset(asset_id: int, db: Session = Depends(get_db)):
    return AssetService(db).delete_asset(asset_id)
