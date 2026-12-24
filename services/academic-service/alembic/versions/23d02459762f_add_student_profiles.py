"""add student profiles

Revision ID: 23d02459762f
Revises: 56f31cdf5c91
Create Date: 2026-12-24 23:31:39.687721

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "23d02459762f"
down_revision: Union[str, Sequence[str], None] = "56f31cdf5c91"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "student_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("department_id", sa.Uuid(), nullable=True),
        sa.Column("year", sa.Integer(), nullable=True),
        sa.Column("gpa", sa.Numeric(precision=4, scale=2), nullable=True),
        sa.Column(
            "is_academic_verified",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("phone", sa.String(length=32), nullable=True),
        sa.Column("skills", sa.JSON(), nullable=False),
        sa.Column("cv_url", sa.String(length=500), nullable=True),
        sa.Column("bank_name", sa.String(length=150), nullable=True),
        sa.Column("bank_account_holder", sa.String(length=255), nullable=True),
        sa.Column("bank_account_number_encrypted", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "gpa IS NULL OR (gpa >= 0 AND gpa <= 4.0)",
            name="ck_student_profiles_gpa_range",
        ),
        sa.CheckConstraint(
            "year IS NULL OR (year >= 1 AND year <= 10)",
            name="ck_student_profiles_year_range",
        ),
        sa.ForeignKeyConstraint(["department_id"], ["departments.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_student_profiles_department_id",
        "student_profiles",
        ["department_id"],
        unique=False,
    )
    op.create_index(
        "ix_student_profiles_is_active", "student_profiles", ["is_active"], unique=False
    )
    op.create_index(
        op.f("ix_student_profiles_student_id"),
        "student_profiles",
        ["student_id"],
        unique=True,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_student_profiles_student_id"), table_name="student_profiles")
    op.drop_index("ix_student_profiles_is_active", table_name="student_profiles")
    op.drop_index("ix_student_profiles_department_id", table_name="student_profiles")
    op.drop_table("student_profiles")
