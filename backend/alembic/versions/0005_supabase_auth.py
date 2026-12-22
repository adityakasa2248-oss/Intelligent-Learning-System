"""Switch users table to Supabase Auth (add supabase_uid, drop password_hash) and add questions.grade_level.

Revision ID: 0005_supabase_auth
Revises: 0004_cycles_and_approval
Create Date: 2026-12-23
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005_supabase_auth"
down_revision: Union[str, None] = "0004_cycles_and_approval"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("supabase_uid", postgresql.UUID(as_uuid=False), nullable=True))
    op.create_index("ix_users_supabase_uid", "users", ["supabase_uid"], unique=True)
    op.drop_column("users", "password_hash")

    op.add_column("questions", sa.Column("grade_level", sa.Integer(), nullable=True))
    op.create_index("ix_questions_grade_level", "questions", ["grade_level"])


def downgrade() -> None:
    op.drop_index("ix_questions_grade_level", table_name="questions")
    op.drop_column("questions", "grade_level")

    op.add_column("users", sa.Column("password_hash", sa.String(255), nullable=False, server_default=""))
    op.drop_index("ix_users_supabase_uid", table_name="users")
    op.drop_column("users", "supabase_uid")
