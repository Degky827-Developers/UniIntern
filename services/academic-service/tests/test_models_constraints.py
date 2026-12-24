import os
import sys
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

os.environ.setdefault("POSTGRES_USER", "uniintern")
os.environ.setdefault("POSTGRES_PASSWORD", "change_me")
os.environ.setdefault("POSTGRES_HOST", "localhost")
os.environ.setdefault("DATABASE_NAME", "academic_test_db")

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.database import Base  # noqa: E402
from app.models import AcademicYear, Department, Program, University  # noqa: E402


@pytest.fixture(scope="module")
def pg_session_factory():
    user = os.getenv("TEST_POSTGRES_USER", "uniintern")
    password = os.getenv("TEST_POSTGRES_PASSWORD", "change_me")
    host = os.getenv("TEST_POSTGRES_HOST", "localhost")
    test_db = os.getenv("TEST_DATABASE_NAME", "academic_test_db")

    admin_url = f"postgresql+psycopg://{user}:{password}@{host}/postgres"
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    try:
        with admin_engine.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": test_db},
            ).scalar()
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{test_db}"'))
    except Exception as exc:
        pytest.skip(f"PostgreSQL test database unavailable: {exc}")
    finally:
        admin_engine.dispose()

    test_url = f"postgresql+psycopg://{user}:{password}@{host}/{test_db}"
    engine = create_engine(test_url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False)
    try:
        yield factory
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_case_insensitive_code_uniqueness_within_parent(pg_session_factory):
    with pg_session_factory() as db:
        u1 = University(name="Uni One", code="AAU")
        db.add(u1)
        db.commit()

        u_dup = University(name="Uni One Dup", code="aau")
        db.add(u_dup)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        d1 = Department(university_id=u1.id, name="CS", code="CS")
        db.add(d1)
        db.commit()

        d_dup = Department(university_id=u1.id, name="CS Lower", code="cs")
        db.add(d_dup)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        p1 = Program(
            university_id=u1.id,
            department_id=d1.id,
            name="Summer Internship",
            code="SUM-2026",
            start_date=date(2026, 6, 1),
            end_date=date(2026, 8, 31),
            duration_weeks=12,
            rules="Weekly reports required.",
        )
        db.add(p1)
        db.commit()

        p_dup = Program(
            university_id=u1.id,
            department_id=d1.id,
            name="Summer Internship Lower",
            code="sum-2026",
            start_date=date(2026, 6, 1),
            end_date=date(2026, 8, 31),
            duration_weeks=12,
        )
        db.add(p_dup)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_academic_year_date_order_and_single_current_per_university(pg_session_factory):
    with pg_session_factory() as db:
        uni = University(name="Uni Two", code="ASTU")
        db.add(uni)
        db.commit()

        bad_year = AcademicYear(
            university_id=uni.id,
            name="Invalid",
            code="2026-BAD",
            start_date=date(2026, 9, 1),
            end_date=date(2026, 8, 31),
        )
        db.add(bad_year)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        y1 = AcademicYear(
            university_id=uni.id,
            name="2025/2026",
            code="2025-2026",
            start_date=date(2025, 9, 1),
            end_date=date(2026, 6, 30),
            is_current=True,
        )
        db.add(y1)
        db.commit()

        y2_current = AcademicYear(
            university_id=uni.id,
            name="2026/2027",
            code="2026-2027",
            start_date=date(2026, 9, 1),
            end_date=date(2027, 6, 30),
            is_current=True,
        )
        db.add(y2_current)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        y2_non_current = AcademicYear(
            university_id=uni.id,
            name="2026/2027",
            code="2026-2027",
            start_date=date(2026, 9, 1),
            end_date=date(2027, 6, 30),
            is_current=False,
        )
        db.add(y2_non_current)
        db.commit()


def test_restrict_prevents_deleting_parent_with_children(pg_session_factory):
    with pg_session_factory() as db:
        uni = University(name="Uni Three", code="JU")
        db.add(uni)
        db.commit()

        dept = Department(university_id=uni.id, name="Engineering", code="ENG")
        db.add(dept)
        db.commit()

        db.delete(uni)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
