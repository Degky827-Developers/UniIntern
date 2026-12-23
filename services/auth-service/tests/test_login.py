import os
import sys
import uuid
from pathlib import Path

import bcrypt
from fastapi.testclient import TestClient

os.environ.setdefault("POSTGRES_USER", "uniintern")
os.environ.setdefault("POSTGRES_PASSWORD", "test_password")
os.environ.setdefault("DATABASE_NAME", "test_db")

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.database import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402


class FakeLoginSession:
    def __init__(self, user):
        self.user = user

    def scalar(self, statement):
        return self.user

    def add(self, item):
        return None

    def flush(self):
        return None

    def commit(self):
        return None


def make_user(*, password="Secure123", verified=True, active=True):
    return User(
        id=uuid.uuid4(),
        email="student@example.com",
        full_name="Amina Hassan",
        password_hash=bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8"),
        role="student",
        is_active=active,
        email_verified=verified,
    )


def login_with(user):
    app.dependency_overrides[get_db] = lambda: FakeLoginSession(user)
    try:
        return TestClient(app).post(
            "/api/v1/auth/login",
            json={"email": "student@example.com", "password": "Secure123"},
        )
    finally:
        app.dependency_overrides.clear()


def test_login_with_correct_credentials():
    response = login_with(make_user())

    assert response.status_code == 200
    assert response.json()["authenticated"] is True
    assert response.json()["user"]["email"] == "student@example.com"


def test_login_with_unknown_email():
    app.dependency_overrides[get_db] = lambda: FakeLoginSession(None)
    try:
        response = TestClient(app).post(
            "/api/v1/auth/login",
            json={"email": "unknown@example.com", "password": "Secure123"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 401


def test_login_with_incorrect_password():
    response = login_with(make_user(password="Different123"))

    assert response.status_code == 401


def test_login_with_unverified_account():
    response = login_with(make_user(verified=False))

    assert response.status_code == 403
    assert "not verified" in response.json()["error"]["message"].lower()


def test_login_with_missing_input():
    app.dependency_overrides[get_db] = lambda: FakeLoginSession(make_user())
    try:
        response = TestClient(app).post("/api/v1/auth/login", json={"email": "student@example.com"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 422
