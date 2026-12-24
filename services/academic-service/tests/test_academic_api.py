import os
import sys
import uuid
from datetime import date, datetime, timezone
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
from app.models import Department, Program, University  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402


class FakeAcademicSession:
    def __init__(self, *, university=None, department=None, program=None, fail_integrity=False):
        self.university = university
        self.department = department
        self.program = program
        self.fail_integrity = fail_integrity
        self.added = []
        self.items = []

    def get(self, model, record_id):
        if model is University and self.university is not None:
            return self.university if self.university.id == record_id else None
        if model is Department and self.department is not None:
            return self.department if self.department.id == record_id else None
        if model is Program and self.program is not None:
            return self.program if self.program.id == record_id else None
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


def test_writes_require_coordinator_or_system_admin():
    client = TestClient(app)

    assert (
        client.post(
            "/api/v1/universities",
            json={"name": "Addis Ababa University", "code": "AAU"},
        ).status_code
        == 401
    )

    student_headers = {"Authorization": f"Bearer {_token('student')}"}
    assert (
        client.post(
            "/api/v1/universities",
            headers=student_headers,
            json={"name": "Addis Ababa University", "code": "AAU"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/departments",
            headers=student_headers,
            json={"university_id": str(uuid.uuid4()), "name": "CS", "code": "CS"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/programs",
            headers=student_headers,
            json={
                "university_id": str(uuid.uuid4()),
                "name": "Summer Internship",
                "code": "SUM-2026",
                "start_date": "2026-06-01",
                "end_date": "2026-08-31",
                "duration_weeks": 12,
            },
        ).status_code
        == 403
    )


def test_coordinator_can_create_department_and_program():
    uni = University(
        id=uuid.uuid4(),
        name="Addis Ababa University",
        code="AAU",
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    app.dependency_overrides[get_db] = lambda: FakeAcademicSession(university=uni)
    coord_headers = {"Authorization": f"Bearer {_token('coordinator')}"}
    try:
        dept_resp = TestClient(app).post(
            "/api/v1/departments",
            headers=coord_headers,
            json={
                "university_id": str(uni.id),
                "name": "Computer Science",
                "code": "CS",
            },
        )
        prog_resp = TestClient(app).post(
            "/api/v1/programs",
            headers=coord_headers,
            json={
                "university_id": str(uni.id),
                "name": "Summer Internship 2026",
                "code": "SUM-2026",
                "start_date": "2026-06-01",
                "end_date": "2026-08-31",
                "duration_weeks": 12,
                "rules": "Weekly reports required.",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert dept_resp.status_code == 201
    assert dept_resp.json()["code"] == "CS"
    assert prog_resp.status_code == 201
    assert prog_resp.json()["duration_weeks"] == 12
    assert prog_resp.json()["rules"] == "Weekly reports required."


def test_get_update_and_deactivate_program():
    now = datetime.now(timezone.utc)
    program = Program(
        id=uuid.uuid4(),
        university_id=uuid.uuid4(),
        department_id=None,
        academic_year_id=None,
        name="Summer Internship 2026",
        code="SUM-2026",
        start_date=date(2026, 6, 1),
        end_date=date(2026, 8, 31),
        duration_weeks=12,
        rules="Weekly reports required.",
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    app.dependency_overrides[get_db] = lambda: FakeAcademicSession(program=program)
    coord_headers = {"Authorization": f"Bearer {_token('coordinator')}"}
    try:
        client = TestClient(app)
        get_resp = client.get(f"/api/v1/programs/{program.id}")
        patch_resp = client.patch(
            f"/api/v1/programs/{program.id}",
            headers=coord_headers,
            json={"duration_weeks": 14},
        )
        del_resp = client.delete(f"/api/v1/programs/{program.id}", headers=coord_headers)
    finally:
        app.dependency_overrides.clear()

    assert get_resp.status_code == 200
    assert patch_resp.status_code == 200
    assert patch_resp.json()["duration_weeks"] == 14
    assert del_resp.status_code == 200
    assert del_resp.json()["is_active"] is False


def test_duplicate_code_returns_409_and_unknown_parent_returns_404():
    uni = University(
        id=uuid.uuid4(),
        name="Addis Ababa University",
        code="AAU",
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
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

    app.dependency_overrides[get_db] = lambda: FakeAcademicSession(university=None)
    try:
        missing_resp = TestClient(app).post(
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
    assert missing_resp.status_code == 404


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


def test_academic_year_and_program_reject_invalid_dates_and_duration():
    headers = {"Authorization": f"Bearer {_token('system_admin')}"}
    client = TestClient(app)

    year_resp = client.post(
        "/api/v1/academic-years",
        headers=headers,
        json={
            "university_id": str(uuid.uuid4()),
            "name": "2026/2027",
            "code": "2026-2027",
            "start_date": "2026-09-01",
            "end_date": "2026-09-01",
        },
    )
    assert year_resp.status_code == 422

    prog_resp = client.post(
        "/api/v1/programs",
        headers=headers,
        json={
            "university_id": str(uuid.uuid4()),
            "name": "Bad Program",
            "code": "BAD",
            "start_date": "2026-09-01",
            "end_date": "2026-08-01",
            "duration_weeks": 0,
        },
    )
    assert prog_resp.status_code == 422
