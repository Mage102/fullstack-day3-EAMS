from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import oauth2_scheme, decode_token
from app.database.session import get_db
from app.models.user import User, UserRole
from app.repositories.user_repo import UserRepo


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    payload = decode_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user = UserRepo(db).get_by_id(int(user_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def require_roles(*roles: UserRole):
    def wrapper(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {[r.value for r in roles]}",
            )
        return current_user
    return wrapper


# Convenience role dependencies
def require_superadmin(current_user: User = Depends(get_current_user)) -> User:
    return require_roles(UserRole.SUPERADMIN)(current_user)


def require_it_admin(current_user: User = Depends(get_current_user)) -> User:
    return require_roles(UserRole.SUPERADMIN, UserRole.IT_ADMIN)(current_user)


def require_manager(current_user: User = Depends(get_current_user)) -> User:
    return require_roles(UserRole.SUPERADMIN, UserRole.IT_ADMIN, UserRole.MANAGER)(current_user)


def require_any(current_user: User = Depends(get_current_user)) -> User:
    return current_user
