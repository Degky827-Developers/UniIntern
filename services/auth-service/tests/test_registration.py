import os
import sys
import uuid
from pathlib import Path

import bcrypt
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

os.environ.setdefault("POSTGRES_USER", "uniintern")
os.environ.setdefault("POSTGRES_PASSWORD", "test_password")
os.environ.setdefault("DATABASE_NAME", "test_db")

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.database import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402


class FakeRegistrationSession:
    def __init__(self):
        self.users = []

    def scalar(self, statement):
        email = statement.compile().params.values()
        email_value = next(iter(email), None)
        return next((user for user in self.users if user.email == email_value), None)

    def add(self, user):
        self.users.append(user)

    def commit(self):
        return None

    def flush(self):
        return None

    def refresh(self, user):
        if user.id is None:
            user.id = uuid.uuid4()

    def scalars(self, statement):
        return FakeRegistrationScalars([])

    def rollback(self):
        return None


class FakeRegistrationScalars:
    def __init__(self, items):
        self.items = items

    def all(self):
        return self.items


def test_registration_returns_user_and_hashes_password():
    session = FakeRegistrationSession()
    app.dependency_overrides[get_db] = lambda: session

    try:
        client = TestClient(app)
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "Student@Example.com",
                "password": "Secure123",
                "full_name": "Amina Hassan",
                "role": "student",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "student@example.com"
    assert body["full_name"] == "Amina Hassan"
    assert body["role"] == "student"
    assert bcrypt.checkpw(b"Secure123", session.users[0].password_hash.encode("utf-8"))
    assert session.users[0].password_hash != "Secure123"


def test_duplicate_registration_is_rejected():
    session = FakeRegistrationSession()
    existing = User(
        id=uuid.uuid4(),
        email="student@example.com",
        full_name="Existing Student",
        password_hash=bcrypt.hashpw(b"Secure123", bcrypt.gensalt()).decode("utf-8"),
        role="student",
    )
    session.users.append(existing)
    app.dependency_overrides[get_db] = lambda: session

    try:
        client = TestClient(app)
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "student@example.com",
                "password": "Secure123",
                "full_name": "Another Student",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 409
