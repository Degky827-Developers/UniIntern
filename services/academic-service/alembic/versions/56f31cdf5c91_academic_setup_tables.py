"""academic setup tables

Revision ID: 56f31cdf5c91
Revises:
Create Date: 2026-12-24 23:24:37.392490

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "56f31cdf5c91"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "universities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_universities_is_active", "universities", ["is_active"], unique=False)
    op.create_index(
        "uq_universities_code_lower",
        "universities",
        [sa.literal_column("lower(code)")],
        unique=True,
    )
    op.create_table(
        "academic_years",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("university_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("is_current", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("end_date > start_date", name="ck_academic_years_date_order"),
        sa.ForeignKeyConstraint(["university_id"], ["universities.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_academic_years_is_active", "academic_years", ["is_active"], unique=False)
    op.create_index(
        "ix_academic_years_university_id", "academic_years", ["university_id"], unique=False
    )
    op.create_index(
        "uq_academic_years_one_current_per_university",
        "academic_years",
        ["university_id"],
        unique=True,
        postgresql_where=sa.text("is_current IS TRUE"),
    )
    op.create_index(
        "uq_academic_years_university_code_lower",
        "academic_years",
        ["university_id", sa.literal_column("lower(code)")],
        unique=True,
    )
    op.create_table(
        "departments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("university_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["university_id"], ["universities.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_departments_is_active", "departments", ["is_active"], unique=False)
    op.create_index(
        "ix_departments_university_id", "departments", ["university_id"], unique=False
    )
    op.create_index(
        "uq_departments_university_code_lower",
        "departments",
        ["university_id", sa.literal_column("lower(code)")],
        unique=True,
    )
    op.create_table(
        "programs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("university_id", sa.Uuid(), nullable=False),
        sa.Column("department_id", sa.Uuid(), nullable=True),
        sa.Column("academic_year_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("duration_weeks", sa.Integer(), nullable=False),
        sa.Column("rules", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("duration_weeks > 0", name="ck_programs_duration_positive"),
        sa.CheckConstraint("end_date > start_date", name="ck_programs_date_order"),
        sa.ForeignKeyConstraint(["academic_year_id"], ["academic_years.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["department_id"], ["departments.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["university_id"], ["universities.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_programs_academic_year_id", "programs", ["academic_year_id"], unique=False
    )
    op.create_index("ix_programs_department_id", "programs", ["department_id"], unique=False)
    op.create_index("ix_programs_is_active", "programs", ["is_active"], unique=False)
    op.create_index("ix_programs_university_id", "programs", ["university_id"], unique=False)
    op.create_index(
        "uq_programs_university_code_lower",
        "programs",
        ["university_id", sa.literal_column("lower(code)")],
        unique=True,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("uq_programs_university_code_lower", table_name="programs")
    op.drop_index("ix_programs_university_id", table_name="programs")
    op.drop_index("ix_programs_is_active", table_name="programs")
    op.drop_index("ix_programs_department_id", table_name="programs")
    op.drop_index("ix_programs_academic_year_id", table_name="programs")
    op.drop_table("programs")
    op.drop_index("uq_departments_university_code_lower", table_name="departments")
    op.drop_index("ix_departments_university_id", table_name="departments")
    op.drop_index("ix_departments_is_active", table_name="departments")
    op.drop_table("departments")
    op.drop_index("uq_academic_years_university_code_lower", table_name="academic_years")
    op.drop_index(
        "uq_academic_years_one_current_per_university",
        table_name="academic_years",
        postgresql_where=sa.text("is_current IS TRUE"),
    )
    op.drop_index("ix_academic_years_university_id", table_name="academic_years")
    op.drop_index("ix_academic_years_is_active", table_name="academic_years")
    op.drop_table("academic_years")
    op.drop_index("uq_universities_code_lower", table_name="universities")
    op.drop_index("ix_universities_is_active", table_name="universities")
    op.drop_table("universities")
