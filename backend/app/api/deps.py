from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token, get_password_hash
from app.db.models import User
from app.db.session import get_db

bearer_scheme = HTTPBearer(auto_error=False)

DEFAULT_WORKSPACE_EMAIL = "studio@local.workspace"


def get_or_create_default_user(db: Session) -> User:
    """Return the passwordless default workspace user for zero-login Studio mode."""
    user = db.query(User).filter(User.email == DEFAULT_WORKSPACE_EMAIL).first()
    if not user:
        user = User(
            email=DEFAULT_WORKSPACE_EMAIL,
            full_name="Studio Creator",
            hashed_password=get_password_hash("workspace-default-key"),
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials:
        return get_or_create_default_user(db)
    user_id = decode_access_token(credentials.credentials)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    return user
