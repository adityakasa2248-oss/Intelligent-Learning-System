"""Add multi-subject hierarchy: subjects, topics, and FKs on concepts, questions, assessment_sessions.

Revision ID: 0002_multi_subject_hierarchy
Revises: 0001_initial_schema
Create Date: 2026-12-22
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_multi_subject_hierarchy"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()

    op.create_table(
        "subjects",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("accent_color", sa.String(30), nullable=False, server_default="blue"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_subjects_id", "subjects", ["id"])
    op.create_index("ix_subjects_code", "subjects", ["code"], unique=True)

    op.create_table(
        "topics",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("subject_id", sa.Integer(), sa.ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("code", sa.String(60), nullable=False),
        sa.Column("name", sa.String(140), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_topics_id", "topics", ["id"])
    op.create_index("ix_topics_subject_id", "topics", ["subject_id"])
    op.create_index("ix_topics_code", "topics", ["code"], unique=True)

    # Add nullable FK columns first so existing rows can be backfilled safely
    op.add_column("concepts", sa.Column("subject_id", sa.Integer(), nullable=True))
    op.add_column("concepts", sa.Column("topic_id", sa.Integer(), nullable=True))
    op.add_column("questions", sa.Column("subject_id", sa.Integer(), nullable=True))
    op.add_column("questions", sa.Column("topic_id", sa.Integer(), nullable=True))
    op.add_column("assessment_sessions", sa.Column("subject_id", sa.Integer(), nullable=True))

    # Backfill existing Mathematics records into MATH subject + appropriate topics
    math_res = bind.execute(
        sa.text(
            """
            INSERT INTO subjects (code, name, description, accent_color, display_order, is_active)
            VALUES ('MATH', 'Mathematics', 'Fractions, arithmetic operations, geometry, and foundational algebra.', 'blue', 1, true)
            ON CONFLICT (code) DO UPDATE SET name = EXCLUDED.name
            RETURNING id
            """
        )
    )
    math_subject_id = math_res.scalar_one()

    topic_defs = [
        ("MATH_FRACTIONS", "Fractions", "Adding, subtracting, and finding fractional parts of quantities.", 1),
        ("MATH_ARITHMETIC", "Arithmetic", "Multi-digit multiplication, division, and place value.", 2),
        ("MATH_ALGEBRA", "Algebra", "Solving one-step and two-step linear equations.", 3),
        ("MATH_GEOMETRY", "Geometry", "Angles, perimeter, area, and geometric properties.", 4),
    ]
    topic_ids: dict[str, int] = {}
    for code, name, desc, order in topic_defs:
        tres = bind.execute(
            sa.text(
                """
                INSERT INTO topics (subject_id, code, name, description, display_order)
                VALUES (:sid, :code, :name, :desc, :order)
                ON CONFLICT (code) DO UPDATE SET name = EXCLUDED.name
                RETURNING id
                """
            ),
            {"sid": math_subject_id, "code": code, "name": name, "desc": desc, "order": order},
        )
        topic_ids[code] = tres.scalar_one()

    # Map existing concept codes to their Mathematics topic
    concept_topic_map = {
        "FRAC_ADD": topic_ids["MATH_FRACTIONS"],
        "FRAC_SUB": topic_ids["MATH_FRACTIONS"],
        "FRAC_QTY": topic_ids["MATH_FRACTIONS"],
        "MULT": topic_ids["MATH_ARITHMETIC"],
        "DIV": topic_ids["MATH_ARITHMETIC"],
        "BASIC_ALG": topic_ids["MATH_ALGEBRA"],
    }
    for c_code, t_id in concept_topic_map.items():
        bind.execute(
            sa.text("UPDATE concepts SET subject_id = :sid, topic_id = :tid WHERE code = :ccode"),
            {"sid": math_subject_id, "tid": t_id, "ccode": c_code},
        )

    # Catch-all for any custom concepts if present
    bind.execute(
        sa.text(
            "UPDATE concepts SET subject_id = :sid, topic_id = :tid WHERE subject_id IS NULL OR topic_id IS NULL"
        ),
        {"sid": math_subject_id, "tid": topic_ids["MATH_ARITHMETIC"]},
    )

    # Backfill questions from their concept's subject_id & topic_id
    bind.execute(
        sa.text(
            """
            UPDATE questions q
            SET subject_id = c.subject_id,
                topic_id = c.topic_id
            FROM concepts c
            WHERE q.concept_id = c.id
            """
        )
    )

    # Backfill existing assessment_sessions to MATH
    bind.execute(
        sa.text("UPDATE assessment_sessions SET subject_id = :sid WHERE subject_id IS NULL"),
        {"sid": math_subject_id},
    )

    # Enforce NOT NULL, FKs, and indexes
    op.alter_column("concepts", "subject_id", nullable=False)
    op.alter_column("concepts", "topic_id", nullable=False)
    op.alter_column("questions", "subject_id", nullable=False)
    op.alter_column("questions", "topic_id", nullable=False)
    op.alter_column("assessment_sessions", "subject_id", nullable=False)

    op.create_foreign_key("fk_concepts_subject_id", "concepts", "subjects", ["subject_id"], ["id"], ondelete="RESTRICT")
    op.create_foreign_key("fk_concepts_topic_id", "concepts", "topics", ["topic_id"], ["id"], ondelete="RESTRICT")
    op.create_foreign_key("fk_questions_subject_id", "questions", "subjects", ["subject_id"], ["id"], ondelete="RESTRICT")
    op.create_foreign_key("fk_questions_topic_id", "questions", "topics", ["topic_id"], ["id"], ondelete="RESTRICT")
    op.create_foreign_key(
        "fk_assessment_sessions_subject_id",
        "assessment_sessions",
        "subjects",
        ["subject_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    op.create_index("ix_concepts_subject_id", "concepts", ["subject_id"])
    op.create_index("ix_concepts_topic_id", "concepts", ["topic_id"])
    op.create_index("ix_questions_subject_id", "questions", ["subject_id"])
    op.create_index("ix_questions_topic_id", "questions", ["topic_id"])
    op.create_index("ix_assessment_sessions_subject_id", "assessment_sessions", ["subject_id"])


def downgrade() -> None:
    op.drop_index("ix_assessment_sessions_subject_id", table_name="assessment_sessions")
    op.drop_index("ix_questions_topic_id", table_name="questions")
    op.drop_index("ix_questions_subject_id", table_name="questions")
    op.drop_index("ix_concepts_topic_id", table_name="concepts")
    op.drop_index("ix_concepts_subject_id", table_name="concepts")

    op.drop_constraint("fk_assessment_sessions_subject_id", "assessment_sessions", type_="foreignkey")
    op.drop_constraint("fk_questions_topic_id", "questions", type_="foreignkey")
    op.drop_constraint("fk_questions_subject_id", "questions", type_="foreignkey")
    op.drop_constraint("fk_concepts_topic_id", "concepts", type_="foreignkey")
    op.drop_constraint("fk_concepts_subject_id", "concepts", type_="foreignkey")

    op.drop_column("assessment_sessions", "subject_id")
    op.drop_column("questions", "topic_id")
    op.drop_column("questions", "subject_id")
    op.drop_column("concepts", "topic_id")
    op.drop_column("concepts", "subject_id")

    op.drop_table("topics")
    op.drop_table("subjects")
