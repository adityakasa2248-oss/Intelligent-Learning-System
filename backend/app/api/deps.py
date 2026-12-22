"""Authentication and role-based access control dependencies backed by Supabase Auth."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.models.user import Student, Teacher, User, UserRole
from app.services.security import verify_supabase_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_supabase_identity(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    """Validate the incoming Supabase Bearer access token and return verified identity claims."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return verify_supabase_token(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc) or "Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_current_user(
    identity: dict = Depends(get_supabase_identity),
    db: Session = Depends(get_db),
) -> User:
    """Load the active local application user linked to the verified Supabase Auth UID."""
    supabase_uid = identity["sub"]
    user = (
        db.query(User)
        .options(joinedload(User.student_profile), joinedload(User.teacher_profile))
        .filter(User.supabase_uid == supabase_uid, User.is_active.is_(True))
        .first()
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User profile not synced yet. Please complete sign-in.",
        )
    return user


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """Return the authenticated User when a valid Supabase token is provided, else None."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        return None
    try:
        identity = verify_supabase_token(credentials.credentials)
    except ValueError:
        return None
    return (
        db.query(User)
        .options(joinedload(User.student_profile), joinedload(User.teacher_profile))
        .filter(User.supabase_uid == identity["sub"], User.is_active.is_(True))
        .first()
    )


def require_student(current_user: User = Depends(get_current_user)) -> Student:
    if current_user.role != UserRole.STUDENT or not current_user.student_profile:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Student access is required for this endpoint.",
        )
    return current_user.student_profile


def require_teacher(current_user: User = Depends(get_current_user)) -> Teacher:
    if current_user.role != UserRole.TEACHER or not current_user.teacher_profile:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Teacher access is required for this endpoint.",
        )
    return current_user.teacher_profile
