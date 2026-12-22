"""Teacher dashboard and analytics endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_teacher
from app.database.session import get_db
from app.models.user import Teacher
from app.schemas.teacher import (
    AllStudentReportsOut,
    GenerateQuestionsRequest,
    GenerateQuestionsResponseOut,
    QuestionReviewRequest,
    StudentDetailOut,
    TeacherCyclesResponseOut,
    TeacherOverviewOut,
    TeacherQuestionsResponseOut,
)
from app.services.analytics_service import (
    build_all_students_cycle_progress,
    build_all_students_full_reports,
    build_student_detail_for_teacher,
    build_teacher_overview,
    generate_teacher_pending_questions,
    list_teacher_questions,
    review_question,
)

router = APIRouter(prefix="/teacher", tags=["Teacher Analytics"])


@router.get("/overview", response_model=TeacherOverviewOut)
def teacher_overview(
    teacher: Teacher = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> dict:
    """Return classroom summary metrics, weak concepts, and misconception patterns."""
    return build_teacher_overview(db)


@router.get("/reports/students", response_model=AllStudentReportsOut)
def teacher_all_student_reports(
    teacher: Teacher = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> dict:
    """Return complete BKT, response prediction, misconception, and EIG reports for every student."""
    return build_all_students_full_reports(db)


@router.get("/students/{student_id}", response_model=StudentDetailOut)
def teacher_student_detail(
    student_id: int,
    teacher: Teacher = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> dict:
    """Return detailed mastery trajectory, BKT, predictions, misconceptions, and EIG for one student."""
    return build_student_detail_for_teacher(db, student_id)


@router.get("/questions", response_model=TeacherQuestionsResponseOut)
def teacher_list_questions(
    subject_id: int | None = Query(default=None),
    approval_status: str | None = Query(default=None),
    source: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=500),
    teacher: Teacher = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> dict:
    """List questions across all 5 subjects with approval status counts for teacher review."""
    return list_teacher_questions(
        db=db,
        subject_id=subject_id,
        approval_status=approval_status,
        source=source,
        search=search,
        limit=limit,
    )


@router.patch("/questions/{question_id}/review")
def teacher_review_question(
    question_id: int,
    payload: QuestionReviewRequest,
    teacher: Teacher = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> dict:
    """Approve, reject, or move a question back to pending status."""
    return review_question(
        db=db,
        teacher=teacher,
        question_id=question_id,
        approval_status=payload.approval_status,
        review_note=payload.review_note,
    )


@router.post("/questions/generate", response_model=GenerateQuestionsResponseOut)
def teacher_generate_pending_questions(
    payload: GenerateQuestionsRequest,
    teacher: Teacher = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> dict:
    """Generate 1..3 new AI questions as 'pending' drafts awaiting teacher approval."""
    return generate_teacher_pending_questions(
        db=db,
        subject_id=payload.subject_id,
        concept_id=payload.concept_id,
        count=payload.count,
    )


@router.get("/cycles", response_model=TeacherCyclesResponseOut)
def teacher_cycle_progress(
    teacher: Teacher = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> dict:
    """Return every student's question-cycle progress across all 5 subjects."""
    return build_all_students_cycle_progress(db)
