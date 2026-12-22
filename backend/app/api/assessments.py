"""Student multi-subject dashboard and adaptive assessment endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_student
from app.database.session import get_db
from app.models.assessment import AssessmentSession
from app.models.curriculum import Subject
from app.models.user import Student, User, UserRole
from app.schemas.assessment import (
    AssessmentSessionOut,
    AssessmentSummaryOut,
    StartAssessmentRequest,
    StudentDashboardOut,
    SubjectDetailForStudentOut,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
)
from app.services.analytics_service import (
    build_student_dashboard,
    build_student_subject_detail,
)
from app.services.assessment_service import (
    get_assessment_summary,
    get_cycle_progress,
    get_pending_question,
    serialize_mastery_list,
    start_assessment,
    submit_answer,
)

router = APIRouter(prefix="/student", tags=["Student & Assessments"])


@router.get("/dashboard", response_model=StudentDashboardOut)
def student_dashboard(
    student: Student = Depends(require_student),
    db: Session = Depends(get_db),
) -> dict:
    """Return the authenticated student's multi-subject dashboard, mastery, and recent history."""
    return build_student_dashboard(db, student)


@router.get("/subjects/{subject_id}", response_model=SubjectDetailForStudentOut)
def student_subject_detail(
    subject_id: int,
    student: Student = Depends(require_student),
    db: Session = Depends(get_db),
) -> dict:
    """Return subject-specific mastery, topic strengths/weaknesses, misconceptions, and history."""
    return build_student_subject_detail(db, student, subject_id)


@router.post("/assessments/start", response_model=AssessmentSessionOut, status_code=status.HTTP_201_CREATED)
def start_new_assessment(
    payload: StartAssessmentRequest,
    student: Student = Depends(require_student),
    db: Session = Depends(get_db),
) -> dict:
    """Start a new subject-scoped adaptive (or baseline) assessment session."""
    return start_assessment(
        db=db,
        student=student,
        subject_id=payload.subject_id,
        subject_code=payload.subject_code,
        mode=payload.mode,
        max_questions=payload.max_questions,
    )


@router.get("/assessments/{session_id}", response_model=AssessmentSessionOut)
def get_assessment_state(
    session_id: int,
    student: Student = Depends(require_student),
    db: Session = Depends(get_db),
) -> dict:
    """Fetch current subject-scoped assessment state and pending selected question."""
    session = (
        db.query(AssessmentSession)
        .filter(AssessmentSession.id == session_id, AssessmentSession.student_id == student.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment session not found.")

    subject = db.query(Subject).filter(Subject.id == session.subject_id).one()
    current_q = get_pending_question(db, session) if session.status.value == "in_progress" else None
    cycle_info = get_cycle_progress(db, student.id, session.subject_id)
    return {
        "id": session.id,
        "subject_id": subject.id,
        "subject_code": subject.code,
        "subject_name": subject.name,
        "status": session.status.value,
        "mode": session.mode.value,
        "max_questions": session.max_questions,
        "total_questions": session.total_questions,
        "correct_count": session.correct_count,
        "started_at": session.started_at,
        "completed_at": session.completed_at,
        "current_question": current_q,
        "mastery": serialize_mastery_list(db, student.id, subject_id=session.subject_id),
        "current_cycle": cycle_info["current_cycle"],
        "attempted_in_cycle": cycle_info["attempted_in_cycle"],
        "approved_pool_size": cycle_info["approved_pool_size"],
        "remaining_in_cycle": cycle_info["remaining_in_cycle"],
        "cycle_advanced": False,
    }


@router.post("/assessments/{session_id}/answer", response_model=SubmitAnswerResponse)
def submit_assessment_answer(
    session_id: int,
    payload: SubmitAnswerRequest,
    student: Student = Depends(require_student),
    db: Session = Depends(get_db),
) -> dict:
    """Submit an answer, update ONLY that subject's concept mastery, and select next question."""
    return submit_answer(
        db=db,
        student=student,
        session_id=session_id,
        question_id=payload.question_id,
        selected_option_id=payload.selected_option_id,
        response_time_ms=payload.response_time_ms,
    )


@router.get("/assessments/{session_id}/summary", response_model=AssessmentSummaryOut)
def assessment_summary(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Return full diagnostic report for a session (student owner or teacher)."""
    session = db.query(AssessmentSession).filter(AssessmentSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment session not found.")

    if current_user.role == UserRole.STUDENT:
        if not current_user.student_profile or session.student_id != current_user.student_profile.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    elif current_user.role != UserRole.TEACHER:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    return get_assessment_summary(db, session)
