import os
import sys
import uuid
from datetime import datetime, timezone
from decimal import Decimal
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

from app.crypto import (  # noqa: E402
    decrypt_account_number,
    encrypt_account_number,
    mask_account_number,
)
from app.database import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Department, StudentProfile  # noqa: E402


class FakeStudentSession:
    def __init__(self, *, profile=None, department=None):
        self.profile = profile
        self.department = department

    def get(self, model, record_id):
        if model is Department and self.department is not None:
            return self.department if self.department.id == record_id else None
        return None

    def scalar(self, stmt):
        stmt_text = str(stmt)
        if "count(" in stmt_text.lower():
            return 1 if self.profile is not None else 0
        return self.profile

    def scalars(self, stmt):
        return self

    def all(self):
        return [self.profile] if self.profile is not None else []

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
        if getattr(obj, "is_academic_verified", None) is None:
            obj.is_academic_verified = False
        self.profile = obj

    def commit(self):
        return None

    def refresh(self, obj):
        return None


def _token(role: str, sub: uuid.UUID | None = None) -> str:
    return jwt.encode(
        {"sub": str(sub or uuid.uuid4()), "role": role, "exp": 4102444800},
        os.environ["JWT_SECRET"],
        algorithm="HS256",
    )


def test_encryption_round_trip_and_masking():
    raw = "1000123456789"
    encrypted = encrypt_account_number(raw)

    assert encrypted != raw
    assert raw not in encrypted
    assert decrypt_account_number(encrypted) == raw
    assert mask_account_number(raw) == "*********6789"
    assert mask_account_number("1234") == "****"
    assert mask_account_number(None) is None


def test_student_bank_details_stores_encrypted_and_returns_masked():
    student_id = uuid.uuid4()
    session = FakeStudentSession()
    app.dependency_overrides[get_db] = lambda: session
    try:
        resp = TestClient(app).put(
            "/api/v1/students/me/bank-details",
            headers={"Authorization": f"Bearer {_token('student', student_id)}"},
            json={
                "bank_name": "Commercial Bank of Ethiopia",
                "account_holder": "Amina Hassan",
                "account_number": "1000123456789",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert resp.status_code == 200
    body = resp.json()
    assert body["bank_name"] == "Commercial Bank of Ethiopia"
    assert body["account_holder"] == "Amina Hassan"
    assert body["masked_account_number"] == "*********6789"
    assert "account_number" not in body
    assert session.profile.bank_account_number_encrypted != "1000123456789"
    assert decrypt_account_number(session.profile.bank_account_number_encrypted) == "1000123456789"


def test_student_cannot_edit_gpa_or_verified_academic_fields():
    student_id = uuid.uuid4()
    verified_profile = StudentProfile(
        id=uuid.uuid4(),
        student_id=student_id,
        department_id=uuid.uuid4(),
        year=3,
        gpa=Decimal("3.85"),
        is_academic_verified=True,
        skills=["Python"],
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    session = FakeStudentSession(profile=verified_profile)
    app.dependency_overrides[get_db] = lambda: session
    headers = {"Authorization": f"Bearer {_token('student', student_id)}"}
    try:
        client = TestClient(app)
        gpa_resp = client.put("/api/v1/students/me/profile", headers=headers, json={"gpa": 4.0})
        year_resp = client.put("/api/v1/students/me/profile", headers=headers, json={"year": 4})
        ok_resp = client.put(
            "/api/v1/students/me/profile",
            headers=headers,
            json={"phone": "+251911000000", "skills": ["Python", "FastAPI"]},
        )
    finally:
        app.dependency_overrides.clear()

    assert gpa_resp.status_code == 403
    assert year_resp.status_code == 403
    assert ok_resp.status_code == 200
    assert ok_resp.json()["phone"] == "+251911000000"
    assert ok_resp.json()["gpa"] == 3.85


def test_coordinator_can_list_and_view_student_profiles_with_masked_bank():
    student_id = uuid.uuid4()
    profile = StudentProfile(
        id=uuid.uuid4(),
        student_id=student_id,
        year=4,
        gpa=Decimal("3.70"),
        is_academic_verified=True,
        skills=["SQL"],
        bank_name="Awash Bank",
        bank_account_holder="Amina Hassan",
        bank_account_number_encrypted=encrypt_account_number("998877665544"),
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    session = FakeStudentSession(profile=profile)
    app.dependency_overrides[get_db] = lambda: session
    try:
        client = TestClient(app)
        assert (
            client.get(
                "/api/v1/students",
                headers={"Authorization": f"Bearer {_token('student', student_id)}"},
            ).status_code
            == 403
        )
        coord_headers = {"Authorization": f"Bearer {_token('coordinator')}"}
        list_resp = client.get("/api/v1/students?page=1&size=20", headers=coord_headers)
        view_resp = client.get(f"/api/v1/students/{student_id}", headers=coord_headers)
    finally:
        app.dependency_overrides.clear()

    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1
    assert list_resp.json()["items"][0]["bank_details"]["masked_account_number"] == "********5544"
    assert view_resp.status_code == 200
    assert view_resp.json()["bank_details"]["masked_account_number"] == "********5544"
