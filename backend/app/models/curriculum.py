"""Curriculum ORM models: Subject, Topic, Concept, MisconceptionTag, Question, AnswerOption."""

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    accent_color: Mapped[str] = mapped_column(String(30), default="blue", nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    topics: Mapped[list["Topic"]] = relationship(
        "Topic", back_populates="subject", cascade="all, delete-orphan", order_by="Topic.display_order"
    )
    concepts: Mapped[list["Concept"]] = relationship("Concept", back_populates="subject")
    questions: Mapped[list["Question"]] = relationship("Question", back_populates="subject")


class Topic(Base):
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    subject_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    subject: Mapped["Subject"] = relationship("Subject", back_populates="topics")
    concepts: Mapped[list["Concept"]] = relationship("Concept", back_populates="topic")
    questions: Mapped[list["Question"]] = relationship("Question", back_populates="topic")


class Concept(Base):
    __tablename__ = "concepts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    subject_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    topic_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("topics.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    p_l0: Mapped[float] = mapped_column(Float, nullable=False, default=0.35)
    p_t: Mapped[float] = mapped_column(Float, nullable=False, default=0.15)
    p_g: Mapped[float] = mapped_column(Float, nullable=False, default=0.20)
    p_s: Mapped[float] = mapped_column(Float, nullable=False, default=0.10)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    subject: Mapped["Subject"] = relationship("Subject", back_populates="concepts")
    topic: Mapped["Topic"] = relationship("Topic", back_populates="concepts")
    questions: Mapped[list["Question"]] = relationship("Question", back_populates="concept")
    misconception_tags: Mapped[list["MisconceptionTag"]] = relationship(
        "MisconceptionTag", back_populates="concept"
    )
    mastery_records: Mapped[list["StudentMastery"]] = relationship(
        "StudentMastery", back_populates="concept"
    )


class MisconceptionTag(Base):
    __tablename__ = "misconception_tags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    remediation_hint: Mapped[str] = mapped_column(Text, default="", nullable=False)
    concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    concept: Mapped["Concept"] = relationship("Concept", back_populates="misconception_tags")
    answer_options: Mapped[list["AnswerOption"]] = relationship(
        "AnswerOption", back_populates="misconception_tag"
    )


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    subject_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    topic_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("topics.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[int] = mapped_column(Integer, nullable=False, default=1)  # 1=easy, 2=medium, 3=hard
    grade_level: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    p_guess: Mapped[float] = mapped_column(Float, nullable=False, default=0.20)
    p_slip: Mapped[float] = mapped_column(Float, nullable=False, default=0.10)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # AI generation tracking metadata (existing seeded questions have is_ai_generated=False, source='seed')
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    generation_source: Mapped[str] = mapped_column(String(60), default="seed", nullable=False)
    generation_id: Mapped[str | None] = mapped_column(String(80), unique=True, nullable=True, index=True)
    generation_model: Mapped[str | None] = mapped_column(String(80), nullable=True)
    generated_for_student_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="SET NULL"), nullable=True, index=True
    )
    generated_for_session_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("assessment_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    generated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_validated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    prompt_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    # Reference provenance & teacher approval workflow
    source_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    approval_status: Mapped[str] = mapped_column(
        String(20), default="approved", nullable=False, index=True
    )  # "approved" | "pending" | "rejected"
    approved_by_teacher_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("teachers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    subject: Mapped["Subject"] = relationship("Subject", back_populates="questions")
    topic: Mapped["Topic"] = relationship("Topic", back_populates="questions")
    concept: Mapped["Concept"] = relationship("Concept", back_populates="questions")
    options: Mapped[list["AnswerOption"]] = relationship(
        "AnswerOption",
        back_populates="question",
        cascade="all, delete-orphan",
        order_by="AnswerOption.label",
    )


class AnswerOption(Base):
    __tablename__ = "answer_options"
    __table_args__ = (UniqueConstraint("question_id", "label", name="uq_question_option_label"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    question_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label: Mapped[str] = mapped_column(String(10), nullable=False)
    text: Mapped[str] = mapped_column(String(255), nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    misconception_tag_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("misconception_tags.id", ondelete="SET NULL"), nullable=True, index=True
    )
    feedback: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    question: Mapped["Question"] = relationship("Question", back_populates="options")
    misconception_tag: Mapped["MisconceptionTag | None"] = relationship(
        "MisconceptionTag", back_populates="answer_options"
    )
