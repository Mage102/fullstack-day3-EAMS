from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.asset import Asset, AssetStatus, AssetType
from app.schemas.asset_schema import AssetCreate, AssetUpdate, AssetFilter


class AssetRepo:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, asset_id: int) -> Optional[Asset]:
        return self.db.query(Asset).filter(
            Asset.id == asset_id, Asset.is_deleted == False
        ).first()

    def get_by_tag(self, asset_tag: str) -> Optional[Asset]:
        return self.db.query(Asset).filter(
            Asset.asset_tag == asset_tag, Asset.is_deleted == False
        ).first()

    def get_all(self, filters: AssetFilter, skip: int = 0, limit: int = 20) -> List[Asset]:
        query = self.db.query(Asset).filter(Asset.is_deleted == False)
        if filters.status:
            query = query.filter(Asset.status == filters.status)
        if filters.asset_type:
            query = query.filter(Asset.asset_type == filters.asset_type)
        if filters.department_id:
            query = query.filter(Asset.department_id == filters.department_id)
        if filters.search:
            query = query.filter(Asset.asset_tag.ilike(f"%{filters.search}%"))
        return query.offset(skip).limit(limit).all()

    def get_total(self, filters: AssetFilter) -> int:
        query = self.db.query(Asset).filter(Asset.is_deleted == False)
        if filters.status:
            query = query.filter(Asset.status == filters.status)
        if filters.asset_type:
            query = query.filter(Asset.asset_type == filters.asset_type)
        if filters.department_id:
            query = query.filter(Asset.department_id == filters.department_id)
        if filters.search:
            query = query.filter(Asset.asset_tag.ilike(f"%{filters.search}%"))
        return query.count()

    def get_by_department(self, department_id: int, skip: int = 0, limit: int = 20) -> List[Asset]:
        return self.db.query(Asset).filter(
            Asset.department_id == department_id,
            Asset.is_deleted == False
        ).offset(skip).limit(limit).all()

    def get_department_total(self, department_id: int) -> int:
        return self.db.query(Asset).filter(
            Asset.department_id == department_id,
            Asset.is_deleted == False
        ).count()

    def create(self, data: AssetCreate) -> Asset:
        asset = Asset(
            asset_tag=data.asset_tag,
            asset_type=data.asset_type,
            brand=data.brand,
            model=data.model,
            purchase_date=data.purchase_date,
            department_id=data.department_id,
        )
        self.db.add(asset)
        self.db.commit()
        self.db.refresh(asset)
        return asset

    def update(self, asset: Asset, data: AssetUpdate) -> Asset:
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(asset, field, value)
        self.db.commit()
        self.db.refresh(asset)
        return asset

    def update_status(self, asset: Asset, status: AssetStatus) -> Asset:
        asset.status = status
        self.db.commit()
        self.db.refresh(asset)
        return asset

    def soft_delete(self, asset: Asset) -> None:
        asset.is_deleted = True
        self.db.commit()
