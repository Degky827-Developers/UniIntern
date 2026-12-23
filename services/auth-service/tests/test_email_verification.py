import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

os.environ.setdefault("POSTGRES_USER", "uniintern")
os.environ.setdefault("POSTGRES_PASSWORD", "test_password")
os.environ.setdefault("DATABASE_NAME", "test_db")

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.database import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import EmailVerificationToken, User  # noqa: E402
from app.routers import auth  # noqa: E402


class FakeVerificationSession:
    def __init__(self, user=None, record=None):
        self.user = user
        self.record = record

    def scalar(self, statement):
        return self.record if self.record is not None else self.user

    def get(self, model, record_id):
        return self.user

    def add(self, item):
        if isinstance(item, EmailVerificationToken):
            self.record = item

    def flush(self):
        return None

    def commit(self):
        return None

    def refresh(self, item):
        return None

    def scalars(self, statement):
        return FakeScalars([])

    def rollback(self):
        return None


class FakeScalars:
    def __init__(self, items):
        self.items = items

    def all(self):
        return self.items


def test_verification_token_is_hashed_and_not_plain_text():
    session = FakeVerificationSession()
    user = User(
        id=uuid.uuid4(),
        email="student@example.com",
        full_name="Amina Hassan",
        password_hash="unused",
        role="student",
    )
    token = auth._create_verification_token(session, user)

    assert len(token) >= 43
    assert session.record.token_hash == auth._token_hash(token)
    assert token not in session.record.token_hash


def test_resend_does_not_reveal_unknown_email():
    session = FakeVerificationSession(user=None)
    app.dependency_overrides[get_db] = lambda: session
    auth._memory_rate_limits.clear()

    try:
        response = TestClient(app).post(
            "/api/v1/auth/verify-email/resend",
            json={"email": "unknown@example.com"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert "If the email is registered" in response.json()["message"]


def test_get_verification_link_does_not_verify_account():
    user = User(
        id=uuid.uuid4(),
        email="student@example.com",
        full_name="Amina Hassan",
        password_hash="unused",
        role="student",
        email_verified=False,
    )
    record = EmailVerificationToken(
        id=uuid.uuid4(),
        user_id=user.id,
        token_hash=auth._token_hash("scanner-opened-link"),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
        used=False,
    )
    session = FakeVerificationSession(user=user, record=record)
    app.dependency_overrides[get_db] = lambda: session

    try:
        response = TestClient(app).get(
            "/api/v1/auth/verify-email",
            params={"token": "scanner-opened-link"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["confirmation_required"] is True
    assert user.email_verified is False
