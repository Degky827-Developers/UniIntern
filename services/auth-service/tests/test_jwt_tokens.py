import os
import sys
import uuid
from pathlib import Path

import jwt

os.environ.setdefault("POSTGRES_USER", "uniintern")
os.environ.setdefault("POSTGRES_PASSWORD", "test_password")
os.environ.setdefault("DATABASE_NAME", "test_db")
os.environ.setdefault("JWT_SECRET", "test-jwt-secret")
os.environ.setdefault("JWT_ALGORITHM", "HS256")

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.models import RefreshToken, User  # noqa: E402
from app.routers.auth import _create_access_token, _token_hash  # noqa: E402
from app.config import settings  # noqa: E402


def test_access_token_contains_contract_claims():
    user = User(
        id=uuid.uuid4(),
        email="student@example.com",
        full_name="Amina Hassan",
        password_hash="unused",
        role="student",
    )

    token = _create_access_token(user)
    payload = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=["HS256"],
    )

    assert payload["sub"] == str(user.id)
    assert payload["role"] == "student"
    assert payload["type"] == "access"
    assert payload["exp"] > payload["iat"]


def test_refresh_token_hash_is_sha256():
    raw_token = "0123456789abcdef"

    assert len(_token_hash(raw_token)) == 64
    assert _token_hash(raw_token) != raw_token


def test_refresh_token_model_stores_only_hash_shape():
    record = RefreshToken(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        token_hash=_token_hash("opaque-refresh-token"),
        expires_at=__import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ),
    )

    assert len(record.token_hash) == 64
