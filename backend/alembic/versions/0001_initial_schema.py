"""Initial schema for PS-4 Intelligent Learning System.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-22
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    user_role_enum = postgresql.ENUM("student", "teacher", name="user_role", create_type=False)
    session_status_enum = postgresql.ENUM(
        "in_progress", "completed", "abandoned", name="session_status", create_type=False
    )
    selection_mode_enum = postgresql.ENUM(
        "adaptive", "fixed", "random", name="selection_mode", create_type=False
    )

    user_role_enum.create(op.get_bind(), checkfirst=True)
    session_status_enum.create(op.get_bind(), checkfirst=True)
    selection_mode_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(150), nullable=False),
        sa.Column("role", user_role_enum, nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("consent_given", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("consent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_users_id", "users", ["id"])
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_role", "users", ["role"])

    op.create_table(
        "concepts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(60), nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("p_l0", sa.Float(), nullable=False, server_default="0.35"),
        sa.Column("p_t", sa.Float(), nullable=False, server_default="0.15"),
        sa.Column("p_g", sa.Float(), nullable=False, server_default="0.20"),
        sa.Column("p_s", sa.Float(), nullable=False, server_default="0.10"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_concepts_id", "concepts", ["id"])
    op.create_index("ix_concepts_code", "concepts", ["code"], unique=True)

    op.create_table(
        "students",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("student_code", sa.String(40), nullable=False),
        sa.Column("grade_level", sa.String(50), nullable=False, server_default="Grade 6-8"),
        sa.Column("learning_goal", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_students_id", "students", ["id"])
    op.create_index("ix_students_student_code", "students", ["student_code"], unique=True)

    op.create_table(
        "teachers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("employee_code", sa.String(40), nullable=False),
        sa.Column("department", sa.String(100), nullable=False, server_default="Mathematics"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_teachers_id", "teachers", ["id"])
    op.create_index("ix_teachers_employee_code", "teachers", ["employee_code"], unique=True)

    op.create_table(
        "misconception_tags",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(80), nullable=False),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("remediation_hint", sa.Text(), nullable=False, server_default=""),
        sa.Column("concept_id", sa.Integer(), sa.ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_misconception_tags_id", "misconception_tags", ["id"])
    op.create_index("ix_misconception_tags_code", "misconception_tags", ["code"], unique=True)
    op.create_index("ix_misconception_tags_concept_id", "misconception_tags", ["concept_id"])

    op.create_table(
        "questions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(60), nullable=False),
        sa.Column("concept_id", sa.Integer(), sa.ForeignKey("concepts.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("difficulty", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("p_guess", sa.Float(), nullable=False, server_default="0.20"),
        sa.Column("p_slip", sa.Float(), nullable=False, server_default="0.10"),
        sa.Column("explanation", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_questions_id", "questions", ["id"])
    op.create_index("ix_questions_code", "questions", ["code"], unique=True)
    op.create_index("ix_questions_concept_id", "questions", ["concept_id"])

    op.create_table(
        "answer_options",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("label", sa.String(10), nullable=False),
        sa.Column("text", sa.String(255), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "misconception_tag_id",
            sa.Integer(),
            sa.ForeignKey("misconception_tags.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("feedback", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("question_id", "label", name="uq_question_option_label"),
    )
    op.create_index("ix_answer_options_id", "answer_options", ["id"])
    op.create_index("ix_answer_options_question_id", "answer_options", ["question_id"])
    op.create_index("ix_answer_options_misconception_tag_id", "answer_options", ["misconception_tag_id"])

    op.create_table(
        "assessment_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", session_status_enum, nullable=False, server_default="in_progress"),
        sa.Column("mode", selection_mode_enum, nullable=False, server_default="adaptive"),
        sa.Column("max_questions", sa.Integer(), nullable=False, server_default="18"),
        sa.Column("total_questions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("correct_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("summary_json", sa.JSON(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_assessment_sessions_id", "assessment_sessions", ["id"])
    op.create_index("ix_assessment_sessions_student_id", "assessment_sessions", ["student_id"])
    op.create_index("ix_assessment_sessions_status", "assessment_sessions", ["status"])

    op.create_table(
        "student_responses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "session_id", sa.Integer(), sa.ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("questions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column(
            "selected_option_id",
            sa.Integer(),
            sa.ForeignKey("answer_options.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("prior_mastery", sa.Float(), nullable=False),
        sa.Column("posterior_mastery", sa.Float(), nullable=False),
        sa.Column("next_mastery", sa.Float(), nullable=False),
        sa.Column("predicted_p_correct", sa.Float(), nullable=False),
        sa.Column(
            "misconception_tag_id",
            sa.Integer(),
            sa.ForeignKey("misconception_tags.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("response_time_ms", sa.Integer(), nullable=True),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("session_id", "question_id", name="uq_session_question_response"),
    )
    op.create_index("ix_student_responses_id", "student_responses", ["id"])
    op.create_index("ix_student_responses_session_id", "student_responses", ["session_id"])
    op.create_index("ix_student_responses_student_id", "student_responses", ["student_id"])
    op.create_index("ix_student_responses_question_id", "student_responses", ["question_id"])
    op.create_index("ix_student_responses_misconception_tag_id", "student_responses", ["misconception_tag_id"])

    op.create_table(
        "student_mastery",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column("concept_id", sa.Integer(), sa.ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("mastery_probability", sa.Float(), nullable=False),
        sa.Column("attempts_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("correct_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_updated", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("student_id", "concept_id", name="uq_student_concept_mastery"),
    )
    op.create_index("ix_student_mastery_id", "student_mastery", ["id"])
    op.create_index("ix_student_mastery_student_id", "student_mastery", ["student_id"])
    op.create_index("ix_student_mastery_concept_id", "student_mastery", ["concept_id"])

    op.create_table(
        "question_selection_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "session_id", sa.Integer(), sa.ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("questions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("concept_id", sa.Integer(), sa.ForeignKey("concepts.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("step_number", sa.Integer(), nullable=False),
        sa.Column("strategy", sa.String(30), nullable=False, server_default="adaptive"),
        sa.Column("predicted_p_correct", sa.Float(), nullable=False),
        sa.Column("current_entropy", sa.Float(), nullable=False),
        sa.Column("expected_posterior_entropy", sa.Float(), nullable=False),
        sa.Column("eig", sa.Float(), nullable=False),
        sa.Column("mastery_at_selection", sa.Float(), nullable=False),
        sa.Column("candidate_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("selection_reason", sa.Text(), nullable=False),
        sa.Column("selected_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("session_id", "question_id", name="uq_session_selected_question"),
        sa.UniqueConstraint("session_id", "step_number", name="uq_session_step_number"),
    )
    op.create_index("ix_question_selection_history_id", "question_selection_history", ["id"])
    op.create_index("ix_question_selection_history_session_id", "question_selection_history", ["session_id"])
    op.create_index("ix_question_selection_history_student_id", "question_selection_history", ["student_id"])
    op.create_index("ix_question_selection_history_question_id", "question_selection_history", ["question_id"])
    op.create_index("ix_question_selection_history_concept_id", "question_selection_history", ["concept_id"])


def downgrade() -> None:
    op.drop_table("question_selection_history")
    op.drop_table("student_mastery")
    op.drop_table("student_responses")
    op.drop_table("assessment_sessions")
    op.drop_table("answer_options")
    op.drop_table("questions")
    op.drop_table("misconception_tags")
    op.drop_table("teachers")
    op.drop_table("students")
    op.drop_table("concepts")
    op.drop_table("users")

    sa.Enum(name="selection_mode").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="session_status").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="user_role").drop(op.get_bind(), checkfirst=True)
