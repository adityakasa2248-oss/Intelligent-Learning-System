"""Authentication profile sync & management endpoints powered by Supabase Auth."""

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, get_supabase_identity
from app.database.session import get_db
from app.models.user import Student, Teacher, User, UserRole
from app.schemas.auth import ProfileSyncRequest, ProfileUpdateRequest, UserProfileResponse
from app.services.assessment_service import ensure_student_mastery_records

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _serialize_user(user: User) -> UserProfileResponse:
    return UserProfileResponse(
        id=user.id,
        supabase_uid=str(user.supabase_uid) if user.supabase_uid else None,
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


@router.post("/sync", response_model=UserProfileResponse)
def sync_profile(
    payload: ProfileSyncRequest = ProfileSyncRequest(),
    identity: dict = Depends(get_supabase_identity),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    """Ensure a local profile row (User + Student/Teacher + mastery) exists for a Supabase Auth user.

    Idempotent: safe to call right after signUp or on every signInWithPassword.
    Reads initial profile metadata from Supabase user_metadata (with optional payload defaults).
    """
    supabase_uid = identity["sub"]
    email = (identity.get("email") or "").strip().lower()
    meta = identity.get("user_metadata") or {}

    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Supabase user account must have an email address.",
        )

    user = (
        db.query(User)
        .options(joinedload(User.student_profile), joinedload(User.teacher_profile))
        .filter(User.supabase_uid == supabase_uid)
        .first()
    )
    if not user:
        user = (
            db.query(User)
            .options(joinedload(User.student_profile), joinedload(User.teacher_profile))
            .filter(User.email == email)
            .first()
        )
        if user and not user.supabase_uid:
            user.supabase_uid = supabase_uid

    if user:
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This user account is inactive.",
            )
        if user.role == UserRole.STUDENT and user.student_profile:
            ensure_student_mastery_records(db, user.student_profile.id)
        db.commit()
        db.refresh(user)
        return _serialize_user(user)

    raw_role = (payload.role or meta.get("role") or "student").strip().lower()
    if raw_role not in ("student", "teacher"):
        raw_role = "student"
    role_enum = UserRole(raw_role)

    full_name = (
        (payload.full_name or meta.get("full_name") or email.split("@")[0]).strip()
    )[:150]
    consent_given = bool(
        payload.consent_given if payload.consent_given is not None else meta.get("consent_given", True)
    )
    if not consent_given:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit consent to store learning diagnostic data is required to register.",
        )

    user = User(
        supabase_uid=supabase_uid,
        email=email,
        full_name=full_name,
        role=role_enum,
        is_active=True,
        consent_given=True,
        consent_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    if role_enum == UserRole.STUDENT:
        grade_level = (payload.grade_level or meta.get("grade_level") or "Grade 6-8").strip()[:50]
        learning_goal_raw = payload.learning_goal or meta.get("learning_goal")
        learning_goal = str(learning_goal_raw).strip()[:255] if learning_goal_raw else None
        student = Student(
            user_id=user.id,
            student_code=f"STU-{uuid4().hex[:6].upper()}",
            grade_level=grade_level,
            learning_goal=learning_goal,
        )
        db.add(student)
        db.flush()
        ensure_student_mastery_records(db, student.id)
    else:
        department = (payload.department or meta.get("department") or "Mathematics").strip()[:100]
        teacher = Teacher(
            user_id=user.id,
            employee_code=f"TCH-{uuid4().hex[:6].upper()}",
            department=department,
        )
        db.add(teacher)
        db.flush()

    db.commit()
    db.refresh(user)
    return _serialize_user(user)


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
