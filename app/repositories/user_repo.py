from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.user import User, UserRole
from app.schemas.user_schema import UserCreate, UserUpdate
from app.core.security import hash_password


class UserRepo:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int) -> Optional[User]:
        return self.db.query(User).filter(User.id == user_id, User.is_deleted == False).first()

    def get_by_email(self, email: str) -> Optional[User]:
        return self.db.query(User).filter(User.email == email, User.is_deleted == False).first()

    def get_all(self, skip: int = 0, limit: int = 20) -> List[User]:
        return self.db.query(User).filter(User.is_deleted == False).offset(skip).limit(limit).all()

    def get_total(self) -> int:
        return self.db.query(User).filter(User.is_deleted == False).count()

    def get_by_department(self, department_id: int) -> List[User]:
        return self.db.query(User).filter(
            User.department_id == department_id,
            User.is_deleted == False
        ).all()

    def create(self, data: UserCreate) -> User:
        user = User(
            name=data.name,
            email=data.email,
            password=hash_password(data.password),
            role=data.role,
            department_id=data.department_id,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update(self, user: User, data: UserUpdate) -> User:
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(user, field, value)
        self.db.commit()
        self.db.refresh(user)
        return user

    def soft_delete(self, user: User) -> None:
        user.is_deleted = True
        self.db.commit()
