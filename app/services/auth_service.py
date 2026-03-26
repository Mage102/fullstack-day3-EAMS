from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.repositories.user_repo import UserRepo
from app.core.security import verify_password, create_access_token
from app.schemas.user_schema import UserLogin, TokenOut, UserOut


class AuthService:
    def __init__(self, db: Session):
        self.user_repo = UserRepo(db)

    def login(self, data: UserLogin) -> TokenOut:
        user = self.user_repo.get_by_email(data.email)
        if not user or not verify_password(data.password, user.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )
        token = create_access_token({"sub": str(user.id), "role": user.role})
        return TokenOut(access_token=token, user=UserOut.model_validate(user))
