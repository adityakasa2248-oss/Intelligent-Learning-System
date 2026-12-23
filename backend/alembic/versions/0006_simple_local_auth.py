"""Restore nullable password_hash for simple username/email + password auth.

Revision ID: 0006_simple_local_auth
Revises: 0005_supabase_auth
Create Date: 2026-12-23
"""

from alembic import op
import sqlalchemy as sa

revision = "0006_simple_local_auth"
down_revision = "0005_supabase_auth"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {col["name"] for col in inspector.get_columns("users")}
    if "password_hash" not in columns:
        op.add_column("users", sa.Column("password_hash", sa.String(length=255), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {col["name"] for col in inspector.get_columns("users")}
    if "password_hash" in columns:
        op.drop_column("users", "password_hash")
