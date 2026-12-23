import os
import sys
import uuid
from pathlib import Path

import jwt
from fastapi.testclient import TestClient

os.environ.setdefault("POSTGRES_USER", "uniintern")
os.environ.setdefault("POSTGRES_PASSWORD", "test_password")
os.environ.setdefault("DATABASE_NAME", "test_db")
os.environ.setdefault("JWT_SECRET", "phase6-test-secret")
os.environ.setdefault("JWT_ALGORITHM", "HS256")

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.database import get_db  # noqa: E402
from app.main import app  # noqa: E402


class EmptyAdminSession:
    def scalars(self, statement):
        return EmptyAdminScalars()


class EmptyAdminScalars:
    def all(self):
        return []


def access_token(role):
    return jwt.encode(
        {
            "sub": str(uuid.uuid4()),
            "role": role,
            "exp": 4102444800,
        },
        "phase6-test-secret",
        algorithm="HS256",
    )


def test_admin_endpoint_accepts_system_admin():
    app.dependency_overrides[get_db] = lambda: EmptyAdminSession()
    try:
        response = TestClient(app).get(
            "/api/v1/auth/admin/users",
            headers={"Authorization": f"Bearer {access_token('system_admin')}"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["items"] == []


def test_admin_endpoint_rejects_student():
    app.dependency_overrides[get_db] = lambda: EmptyAdminSession()
    try:
        response = TestClient(app).get(
            "/api/v1/auth/admin/users",
            headers={"Authorization": f"Bearer {access_token('student')}"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 403


def test_admin_endpoint_requires_authentication():
    response = TestClient(app).get("/api/v1/auth/admin/users")

    assert response.status_code == 401
