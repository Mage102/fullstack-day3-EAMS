from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.repositories.asset_repo import AssetRepo
from app.repositories.department_repo import DepartmentRepo
from app.schemas.asset_schema import AssetCreate, AssetUpdate, AssetFilter, AssetOut
from app.core.pagination import PaginationParams, PaginatedResponse


class AssetService:
    def __init__(self, db: Session):
        self.asset_repo = AssetRepo(db)
        self.dept_repo = DepartmentRepo(db)

    def create_asset(self, data: AssetCreate) -> AssetOut:
        if self.asset_repo.get_by_tag(data.asset_tag):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Asset with tag '{data.asset_tag}' already exists",
            )
        if data.department_id and not self.dept_repo.get_by_id(data.department_id):
            raise HTTPException(status_code=404, detail="Department not found")
        asset = self.asset_repo.create(data)
        return AssetOut.model_validate(asset)

    def get_asset(self, asset_id: int) -> AssetOut:
        asset = self.asset_repo.get_by_id(asset_id)
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        return AssetOut.model_validate(asset)

    def list_assets(self, filters: AssetFilter, params: PaginationParams) -> PaginatedResponse[AssetOut]:
        items = self.asset_repo.get_all(filters, skip=params.offset, limit=params.size)
        total = self.asset_repo.get_total(filters)
        return PaginatedResponse.create(
            items=[AssetOut.model_validate(a) for a in items],
            total=total,
            params=params,
        )

    def list_department_assets(self, department_id: int, params: PaginationParams) -> PaginatedResponse[AssetOut]:
        if not self.dept_repo.get_by_id(department_id):
            raise HTTPException(status_code=404, detail="Department not found")
        items = self.asset_repo.get_by_department(department_id, skip=params.offset, limit=params.size)
        total = self.asset_repo.get_department_total(department_id)
        return PaginatedResponse.create(
            items=[AssetOut.model_validate(a) for a in items],
            total=total,
            params=params,
        )

    def update_asset(self, asset_id: int, data: AssetUpdate) -> AssetOut:
        asset = self.asset_repo.get_by_id(asset_id)
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        updated = self.asset_repo.update(asset, data)
        return AssetOut.model_validate(updated)

    def delete_asset(self, asset_id: int) -> dict:
        asset = self.asset_repo.get_by_id(asset_id)
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        self.asset_repo.soft_delete(asset)
        return {"message": "Asset deleted successfully"}
