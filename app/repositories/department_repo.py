from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.department import Department
from app.schemas.department_schema import DepartmentCreate, DepartmentUpdate


class DepartmentRepo:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, dept_id: int) -> Optional[Department]:
        return self.db.query(Department).filter(
            Department.id == dept_id, Department.is_deleted == False
        ).first()

    def get_by_name(self, name: str) -> Optional[Department]:
        return self.db.query(Department).filter(
            Department.name == name, Department.is_deleted == False
        ).first()

    def get_all(self, skip: int = 0, limit: int = 20) -> List[Department]:
        return self.db.query(Department).filter(
            Department.is_deleted == False
        ).offset(skip).limit(limit).all()

    def get_total(self) -> int:
        return self.db.query(Department).filter(Department.is_deleted == False).count()

    def create(self, data: DepartmentCreate) -> Department:
        dept = Department(name=data.name, manager_id=data.manager_id)
        self.db.add(dept)
        self.db.commit()
        self.db.refresh(dept)
        return dept

    def update(self, dept: Department, data: DepartmentUpdate) -> Department:
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(dept, field, value)
        self.db.commit()
        self.db.refresh(dept)
        return dept

    def soft_delete(self, dept: Department) -> None:
        dept.is_deleted = True
        self.db.commit()
