"""Add AI question generation tracking columns to questions table.

Revision ID: 0003_ai_question_generation
Revises: 0002_multi_subject_hierarchy
Create Date: 2026-12-22
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_ai_question_generation"
down_revision: Union[str, None] = "0002_multi_subject_hierarchy"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "questions",
        sa.Column("is_ai_generated", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.add_column(
        "questions",
        sa.Column("generation_source", sa.String(60), nullable=False, server_default="seed"),
    )
    op.add_column("questions", sa.Column("generation_id", sa.String(80), nullable=True))
    op.add_column("questions", sa.Column("generation_model", sa.String(80), nullable=True))
    op.add_column("questions", sa.Column("generated_for_student_id", sa.Integer(), nullable=True))
    op.add_column("questions", sa.Column("generated_for_session_id", sa.Integer(), nullable=True))
    op.add_column("questions", sa.Column("generated_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "questions",
        sa.Column("is_validated", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    op.add_column("questions", sa.Column("prompt_hash", sa.String(64), nullable=True))

    op.create_foreign_key(
        "fk_questions_generated_for_student_id",
        "questions",
        "students",
        ["generated_for_student_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_questions_generated_for_session_id",
        "questions",
        "assessment_sessions",
        ["generated_for_session_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_index("ix_questions_is_ai_generated", "questions", ["is_ai_generated"])
    op.create_index("ix_questions_generation_id", "questions", ["generation_id"], unique=True)
    op.create_index("ix_questions_generated_for_student_id", "questions", ["generated_for_student_id"])
    op.create_index("ix_questions_generated_for_session_id", "questions", ["generated_for_session_id"])
    op.create_index("ix_questions_prompt_hash", "questions", ["prompt_hash"])


def downgrade() -> None:
    op.drop_index("ix_questions_prompt_hash", table_name="questions")
    op.drop_index("ix_questions_generated_for_session_id", table_name="questions")
    op.drop_index("ix_questions_generated_for_student_id", table_name="questions")
    op.drop_index("ix_questions_generation_id", table_name="questions")
    op.drop_index("ix_questions_is_ai_generated", table_name="questions")

    op.drop_constraint("fk_questions_generated_for_session_id", "questions", type_="foreignkey")
    op.drop_constraint("fk_questions_generated_for_student_id", "questions", type_="foreignkey")

    op.drop_column("questions", "prompt_hash")
    op.drop_column("questions", "is_validated")
    op.drop_column("questions", "generated_at")
    op.drop_column("questions", "generated_for_session_id")
    op.drop_column("questions", "generated_for_student_id")
    op.drop_column("questions", "generation_model")
    op.drop_column("questions", "generation_id")
    op.drop_column("questions", "generation_source")
    op.drop_column("questions", "is_ai_generated")
