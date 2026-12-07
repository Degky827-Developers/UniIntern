import time

import jwt
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from uniintern_common.errors import register_error_handlers
from uniintern_common.security import Role, get_current_user, require_role

TEST_SECRET = "test-secret-key-for-unit-tests"


def _make_app() -> FastAPI:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/me")
    def me(user: dict = Depends(get_current_user)):
        return {"user": user}

    @app.get("/coordinator-only")
    def coordinator_only(user: dict = Depends(require_role(Role.coordinator))):
        return {"user": user}

    return app


def _make_token(role: str = "student", secret: str = TEST_SECRET, exp_offset: int = 300) -> str:
    payload = {
        "sub": "11111111-1111-1111-1111-111111111111",
        "role": role,
        "exp": int(time.time()) + exp_offset,
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def test_valid_student_token_passes_get_current_user(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", TEST_SECRET)
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    client = TestClient(_make_app())

    token = _make_token(role=Role.student.value)
    resp = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 200
    assert resp.json()["user"]["role"] == "student"


def test_student_token_rejected_403_by_require_role_coordinator(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", TEST_SECRET)
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    client = TestClient(_make_app())

    token = _make_token(role=Role.student.value)
    resp = client.get("/coordinator-only", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 403
    assert resp.json() == {
        "error": {"code": 403, "message": "Not allowed for this role"}
    }


def test_bad_token_returns_401_standard_error_json(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", TEST_SECRET)
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    client = TestClient(_make_app())

    resp = client.get("/me", headers={"Authorization": "Bearer not.a.valid.token"})

    assert resp.status_code == 401
    assert resp.json() == {
        "error": {"code": 401, "message": "Invalid or expired token"}
    }
