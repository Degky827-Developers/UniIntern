import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import jwt
from fastapi.testclient import TestClient

os.environ.setdefault("POSTGRES_USER", "uniintern")
os.environ.setdefault("POSTGRES_PASSWORD", "test_password")
os.environ.setdefault("DATABASE_NAME", "test_db")
os.environ.setdefault("JWT_SECRET", "academic-service-test-secret-32-bytes")
os.environ.setdefault("JWT_ALGORITHM", "HS256")

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.database import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Department, University  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402


class FakeAcademicSession:
    def __init__(self, *, university=None, fail_integrity=False):
        self.university = university
        self.fail_integrity = fail_integrity
        self.added = []
        self.items = []

    def get(self, model, record_id):
        if model is University and self.university is not None:
            return self.university if self.university.id == record_id else None
        return None

    def add(self, obj):
        if getattr(obj, "id", None) is None:
            obj.id = uuid.uuid4()
        now = datetime.now(timezone.utc)
        if getattr(obj, "created_at", None) is None:
            obj.created_at = now
        if getattr(obj, "updated_at", None) is None:
            obj.updated_at = now
        if getattr(obj, "is_active", None) is None:
            obj.is_active = True
        self.added.append(obj)

    def commit(self):
        if self.fail_integrity:
            raise IntegrityError("stmt", {}, Exception("duplicate"))

    def rollback(self):
        return None

    def refresh(self, obj):
        return None

    def scalar(self, stmt):
        return len(self.items)

    def scalars(self, stmt):
        return self

    def all(self):
        return self.items


def _token(role: str) -> str:
    return jwt.encode(
        {"sub": str(uuid.uuid4()), "role": role, "exp": 4102444800},
        os.environ["JWT_SECRET"],
        algorithm="HS256",
    )


def test_create_university_requires_admin_or_coordinator():
    resp = TestClient(app).post(
        "/api/v1/universities",
        json={"name": "Addis Ababa University", "code": "AAU"},
    )
    assert resp.status_code == 401

    resp = TestClient(app).post(
        "/api/v1/universities",
        headers={"Authorization": f"Bearer {_token('student')}"},
        json={"name": "Addis Ababa University", "code": "AAU"},
    )
    assert resp.status_code == 403


def test_create_department_and_duplicate_returns_409():
    uni = University(
        id=uuid.uuid4(),
        name="Addis Ababa University",
        code="AAU",
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    app.dependency_overrides[get_db] = lambda: FakeAcademicSession(university=uni)
    try:
        resp = TestClient(app).post(
            "/api/v1/departments",
            headers={"Authorization": f"Bearer {_token('system_admin')}"},
            json={
                "university_id": str(uni.id),
                "name": "Computer Science",
                "code": "CS",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert resp.status_code == 201
    assert resp.json()["code"] == "CS"

    app.dependency_overrides[get_db] = lambda: FakeAcademicSession(
        university=uni, fail_integrity=True
    )
    try:
        dup_resp = TestClient(app).post(
            "/api/v1/departments",
            headers={"Authorization": f"Bearer {_token('coordinator')}"},
            json={
                "university_id": str(uni.id),
                "name": "Computer Science",
                "code": "cs",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert dup_resp.status_code == 409


def test_create_department_unknown_university_returns_404():
    app.dependency_overrides[get_db] = lambda: FakeAcademicSession(university=None)
    try:
        resp = TestClient(app).post(
            "/api/v1/departments",
            headers={"Authorization": f"Bearer {_token('system_admin')}"},
            json={
                "university_id": str(uuid.uuid4()),
                "name": "Software Engineering",
                "code": "SE",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert resp.status_code == 404


def test_list_departments_uses_pagination_envelope():
    dept = Department(
        id=uuid.uuid4(),
        university_id=uuid.uuid4(),
        name="Computer Science",
        code="CS",
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    session = FakeAcademicSession()
    session.items = [dept]
    app.dependency_overrides[get_db] = lambda: session
    try:
        resp = TestClient(app).get("/api/v1/departments?page=1&size=20")
    finally:
        app.dependency_overrides.clear()

    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1
    assert body["page"] == 1
    assert body["size"] == 20
    assert body["items"][0]["code"] == "CS"


def test_academic_year_rejects_end_date_not_after_start_date():
    resp = TestClient(app).post(
        "/api/v1/academic-years",
        headers={"Authorization": f"Bearer {_token('system_admin')}"},
        json={
            "university_id": str(uuid.uuid4()),
            "name": "2026/2027",
            "code": "2026-2027",
            "start_date": "2026-09-01",
            "end_date": "2026-09-01",
        },
    )
    assert resp.status_code == 422
