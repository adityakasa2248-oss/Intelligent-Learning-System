"""Add teacher approval columns to questions and create question cycle tracking tables.

Revision ID: 0004_cycles_and_approval
Revises: 0003_ai_question_generation
Create Date: 2026-12-23
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_cycles_and_approval"
down_revision: Union[str, None] = "0003_ai_question_generation"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Teacher approval & source reference metadata on existing questions table
    op.add_column("questions", sa.Column("source_reference", sa.String(255), nullable=True))
    op.add_column(
        "questions",
        sa.Column("approval_status", sa.String(20), nullable=False, server_default="approved"),
    )
    op.add_column("questions", sa.Column("approved_by_teacher_id", sa.Integer(), nullable=True))
    op.add_column("questions", sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("questions", sa.Column("review_note", sa.Text(), nullable=True))

    op.create_foreign_key(
        "fk_questions_approved_by_teacher_id",
        "questions",
        "teachers",
        ["approved_by_teacher_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_questions_approval_status", "questions", ["approval_status"])
    op.create_index("ix_questions_approved_by_teacher_id", "questions", ["approved_by_teacher_id"])

    # 2. Active cycle counter per (student, subject)
    op.create_table(
        "student_subject_cycles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column("subject_id", sa.Integer(), sa.ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("current_cycle", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("student_id", "subject_id", name="uq_student_subject_cycle"),
    )
    op.create_index("ix_student_subject_cycles_id", "student_subject_cycles", ["id"])
    op.create_index("ix_student_subject_cycles_student_id", "student_subject_cycles", ["student_id"])
    op.create_index("ix_student_subject_cycles_subject_id", "student_subject_cycles", ["subject_id"])

    # 3. Attempt log per (student, subject, cycle_number, question_id)
    op.create_table(
        "question_cycle_attempts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
        sa.Column("subject_id", sa.Integer(), sa.ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("questions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("assessment_sessions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("selected_option_id", sa.Integer(), sa.ForeignKey("answer_options.id", ondelete="SET NULL"), nullable=True),
        sa.Column("cycle_number", sa.Integer(), nullable=False),
        sa.Column("attempt_status", sa.String(20), nullable=False, server_default="attempted"),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("attempted_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint(
            "student_id",
            "subject_id",
            "cycle_number",
            "question_id",
            name="uq_student_subject_cycle_question",
        ),
    )
    op.create_index("ix_question_cycle_attempts_id", "question_cycle_attempts", ["id"])
    op.create_index("ix_question_cycle_attempts_student_id", "question_cycle_attempts", ["student_id"])
    op.create_index("ix_question_cycle_attempts_subject_id", "question_cycle_attempts", ["subject_id"])
    op.create_index("ix_question_cycle_attempts_question_id", "question_cycle_attempts", ["question_id"])
    op.create_index("ix_question_cycle_attempts_session_id", "question_cycle_attempts", ["session_id"])
    op.create_index("ix_question_cycle_attempts_cycle_number", "question_cycle_attempts", ["cycle_number"])

    # Backfill existing student responses into cycle 1 so existing students keep accurate no-repetition tracking
    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            INSERT INTO student_subject_cycles (student_id, subject_id, current_cycle)
            SELECT DISTINCT sr.student_id, q.subject_id, 1
            FROM student_responses sr
            JOIN questions q ON q.id = sr.question_id
            ON CONFLICT (student_id, subject_id) DO NOTHING
            """
        )
    )
    bind.execute(
        sa.text(
            """
            INSERT INTO question_cycle_attempts
                (student_id, subject_id, question_id, session_id, selected_option_id, cycle_number, attempt_status, is_correct, attempted_at)
            SELECT sr.student_id, q.subject_id, sr.question_id, sr.session_id, sr.selected_option_id, 1, 'attempted', sr.is_correct, sr.answered_at
            FROM student_responses sr
            JOIN questions q ON q.id = sr.question_id
            ON CONFLICT (student_id, subject_id, cycle_number, question_id) DO NOTHING
            """
        )
    )


def downgrade() -> None:
    op.drop_table("question_cycle_attempts")
    op.drop_table("student_subject_cycles")

    op.drop_index("ix_questions_approved_by_teacher_id", table_name="questions")
    op.drop_index("ix_questions_approval_status", table_name="questions")
    op.drop_constraint("fk_questions_approved_by_teacher_id", "questions", type_="foreignkey")
    op.drop_column("questions", "review_note")
    op.drop_column("questions", "approved_at")
    op.drop_column("questions", "approved_by_teacher_id")
    op.drop_column("questions", "approval_status")
    op.drop_column("questions", "source_reference")
