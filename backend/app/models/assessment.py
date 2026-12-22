"""Assessment ORM models: AssessmentSession, StudentResponse, StudentMastery, QuestionSelectionHistory."""

import enum
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SessionStatus(str, enum.Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class SelectionMode(str, enum.Enum):
    ADAPTIVE = "adaptive"
    FIXED = "fixed"
    RANDOM = "random"


class AssessmentSession(Base):
    __tablename__ = "assessment_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subject_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    status: Mapped[SessionStatus] = mapped_column(
        Enum(
            SessionStatus,
            name="session_status",
            values_callable=lambda obj: [e.value for e in obj],
        ),
        default=SessionStatus.IN_PROGRESS,
        nullable=False,
        index=True,
    )
    mode: Mapped[SelectionMode] = mapped_column(
        Enum(
            SelectionMode,
            name="selection_mode",
            values_callable=lambda obj: [e.value for e in obj],
        ),
        default=SelectionMode.ADAPTIVE,
        nullable=False,
    )
    max_questions: Mapped[int] = mapped_column(Integer, default=18, nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    summary_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    student: Mapped["Student"] = relationship("Student", back_populates="sessions")
    subject: Mapped["Subject"] = relationship("Subject")
    responses: Mapped[list["StudentResponse"]] = relationship(
        "StudentResponse",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="StudentResponse.answered_at",
    )
    selection_history: Mapped[list["QuestionSelectionHistory"]] = relationship(
        "QuestionSelectionHistory",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="QuestionSelectionHistory.step_number",
    )


class StudentResponse(Base):
    __tablename__ = "student_responses"
    __table_args__ = (
        UniqueConstraint("session_id", "question_id", name="uq_session_question_response"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("questions.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    selected_option_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("answer_options.id", ondelete="RESTRICT"), nullable=False
    )
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    prior_mastery: Mapped[float] = mapped_column(Float, nullable=False)
    posterior_mastery: Mapped[float] = mapped_column(Float, nullable=False)
    next_mastery: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_p_correct: Mapped[float] = mapped_column(Float, nullable=False)
    misconception_tag_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("misconception_tags.id", ondelete="SET NULL"), nullable=True, index=True
    )
    response_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    answered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session: Mapped["AssessmentSession"] = relationship("AssessmentSession", back_populates="responses")
    student: Mapped["Student"] = relationship("Student", back_populates="responses")
    question: Mapped["Question"] = relationship("Question")
    selected_option: Mapped["AnswerOption"] = relationship("AnswerOption")
    misconception_tag: Mapped["MisconceptionTag | None"] = relationship("MisconceptionTag")


class StudentMastery(Base):
    __tablename__ = "student_mastery"
    __table_args__ = (
        UniqueConstraint("student_id", "concept_id", name="uq_student_concept_mastery"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    mastery_probability: Mapped[float] = mapped_column(Float, nullable=False)
    attempts_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    student: Mapped["Student"] = relationship("Student", back_populates="mastery_records")
    concept: Mapped["Concept"] = relationship("Concept", back_populates="mastery_records")


class QuestionSelectionHistory(Base):
    __tablename__ = "question_selection_history"
    __table_args__ = (
        UniqueConstraint("session_id", "question_id", name="uq_session_selected_question"),
        UniqueConstraint("session_id", "step_number", name="uq_session_step_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("questions.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    strategy: Mapped[str] = mapped_column(String(30), default="adaptive", nullable=False)
    predicted_p_correct: Mapped[float] = mapped_column(Float, nullable=False)
    current_entropy: Mapped[float] = mapped_column(Float, nullable=False)
    expected_posterior_entropy: Mapped[float] = mapped_column(Float, nullable=False)
    eig: Mapped[float] = mapped_column(Float, nullable=False)
    mastery_at_selection: Mapped[float] = mapped_column(Float, nullable=False)
    candidate_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    selection_reason: Mapped[str] = mapped_column(Text, nullable=False)
    selected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session: Mapped["AssessmentSession"] = relationship(
        "AssessmentSession", back_populates="selection_history"
    )
    student: Mapped["Student"] = relationship("Student", back_populates="selection_history")
    question: Mapped["Question"] = relationship("Question")
    concept: Mapped["Concept"] = relationship("Concept")


class StudentSubjectCycle(Base):
    """Tracks the active no-repetition question cycle number per (student, subject)."""

    __tablename__ = "student_subject_cycles"
    __table_args__ = (
        UniqueConstraint("student_id", "subject_id", name="uq_student_subject_cycle"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subject_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    current_cycle: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    student: Mapped["Student"] = relationship("Student")
    subject: Mapped["Subject"] = relationship("Subject")


class QuestionCycleAttempt(Base):
    """Historical log of every question attempt within a student's subject cycle.

    The UNIQUE(student_id, subject_id, cycle_number, question_id) constraint guarantees
    at the PostgreSQL level that a student cannot attempt the same question twice in
    one cycle. Previous cycles are preserved permanently for analytics and history.
    """

    __tablename__ = "question_cycle_attempts"
    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "subject_id",
            "cycle_number",
            "question_id",
            name="uq_student_subject_cycle_question",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subject_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("questions.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    session_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("assessment_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    selected_option_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("answer_options.id", ondelete="SET NULL"), nullable=True
    )
    cycle_number: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    attempt_status: Mapped[str] = mapped_column(String(20), default="attempted", nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    attempted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    student: Mapped["Student"] = relationship("Student")
    subject: Mapped["Subject"] = relationship("Subject")
    question: Mapped["Question"] = relationship("Question")
