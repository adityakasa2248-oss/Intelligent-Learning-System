"""Simple authentication endpoints (username or email + password, no email link required)."""

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import Student, Teacher, User, UserRole
from app.schemas.auth import (
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    TokenResponse,
    UserProfileResponse,
)
from app.services.assessment_service import ensure_student_mastery_records
from app.services.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _serialize_user(user: User) -> UserProfileResponse:
    return UserProfileResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role.value,
        consent_given=user.consent_given,
        consent_at=user.consent_at,
        created_at=user.created_at,
        student_id=user.student_profile.id if user.student_profile else None,
        student_code=user.student_profile.student_code if user.student_profile else None,
        grade_level=user.student_profile.grade_level if user.student_profile else None,
        learning_goal=user.student_profile.learning_goal if user.student_profile else None,
        teacher_id=user.teacher_profile.id if user.teacher_profile else None,
        employee_code=user.teacher_profile.employee_code if user.teacher_profile else None,
        department=user.teacher_profile.department if user.teacher_profile else None,
    )


def _normalize_identifier(value: str) -> str:
    return value.strip().lower()


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Register immediately with any username or email and password (no email confirmation)."""
    if not payload.consent_given:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit consent to store learning diagnostic data is required to register.",
        )

    identifier = _normalize_identifier(payload.email)
    if not identifier:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter a username or email.",
        )
    if db.query(User).filter(User.email == identifier).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this username or email already exists.",
        )

    role_enum = UserRole(payload.role)
    user = User(
        email=identifier,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role=role_enum,
        is_active=True,
        consent_given=True,
        consent_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    if role_enum == UserRole.STUDENT:
        student = Student(
            user_id=user.id,
            student_code=f"STU-{uuid4().hex[:6].upper()}",
            grade_level=(payload.grade_level or "").strip() or "Grade 6-8",
            learning_goal=payload.learning_goal.strip() if payload.learning_goal else None,
        )
        db.add(student)
        db.flush()
        ensure_student_mastery_records(db, student.id)
    else:
        teacher = Teacher(
            user_id=user.id,
            employee_code=f"TCH-{uuid4().hex[:6].upper()}",
            department=(payload.department or "").strip() or "Mathematics",
        )
        db.add(teacher)
        db.flush()

    db.commit()
    db.refresh(user)

    token, expires_in = create_access_token(user.id, user.role.value, user.email)
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=_serialize_user(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate using username or email and password (no email link required)."""
    identifier = _normalize_identifier(payload.email)
    user = db.query(User).filter(User.email == identifier, User.is_active.is_(True)).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )

    token, expires_in = create_access_token(user.id, user.role.value, user.email)
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=_serialize_user(user),
    )


@router.get("/me", response_model=UserProfileResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserProfileResponse:
    """Return the authenticated user's profile."""
    return _serialize_user(current_user)


@router.patch("/me", response_model=UserProfileResponse)
def update_me(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    """Update editable profile fields for the authenticated user."""
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if current_user.student_profile:
        if payload.grade_level is not None:
            current_user.student_profile.grade_level = payload.grade_level.strip()
        if payload.learning_goal is not None:
            current_user.student_profile.learning_goal = payload.learning_goal.strip()
    db.commit()
    db.refresh(current_user)
    return _serialize_user(current_user)
