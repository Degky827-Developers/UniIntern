import base64
import json
import time

import jwt
import pytest
from conftest import TEST_JWT_SECRET
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from uniintern_common.errors import register_error_handlers
from uniintern_common.security import Role, get_current_user, require_role


def _make_app() -> FastAPI:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/me")
    def me(user: dict = Depends(get_current_user)):
        return {"user": user}

    @app.get("/student-only")
    def student_only(user: dict = Depends(require_role(Role.student))):
        return {"user": user}

    @app.get("/coordinator-only")
    def coordinator_only(user: dict = Depends(require_role(Role.coordinator))):
        return {"user": user}

    @app.get("/items")
    def items(page: int = 1):
        return {"page": page}

    @app.get("/boom")
    def boom():
        raise RuntimeError("unexpected failure")

    return app


def _make_token(
    role: str | None = "student",
    secret: str = TEST_JWT_SECRET,
    exp_offset: int | None = 300,
) -> str:
    payload: dict = {"sub": "11111111-1111-1111-1111-111111111111"}
    if role is not None:
        payload["role"] = role
    if exp_offset is not None:
        payload["exp"] = int(time.time()) + exp_offset
    return jwt.encode(payload, secret, algorithm="HS256")


def _b64url(data: dict) -> str:
    raw = json.dumps(data, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def test_valid_token_and_matching_role_returns_200():
    client = TestClient(_make_app())
    token = _make_token(role=Role.student.value)

    resp = client.get("/student-only", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 200
    assert resp.json()["user"]["role"] == "student"


def test_wrong_role_returns_403_standard_error_json():
    client = TestClient(_make_app())
    token = _make_token(role=Role.student.value)

    resp = client.get("/coordinator-only", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 403
    assert resp.json() == {
        "error": {"code": 403, "message": "Not allowed for this role"}
    }


def test_missing_authorization_header_returns_401():
    client = TestClient(_make_app())

    resp = client.get("/me")

    assert resp.status_code == 401
    assert resp.headers.get("www-authenticate") == "Bearer"
    assert resp.json() == {"error": {"code": 401, "message": "Not authenticated"}}


def test_garbage_token_returns_401():
    client = TestClient(_make_app())

    resp = client.get("/me", headers={"Authorization": "Bearer not.a.valid.token"})

    assert resp.status_code == 401
    assert resp.json() == {
        "error": {"code": 401, "message": "Invalid or expired token"}
    }


def test_expired_token_returns_401():
    client = TestClient(_make_app())
    token = _make_token(exp_offset=-60)

    resp = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 401
    assert resp.json() == {
        "error": {"code": 401, "message": "Invalid or expired token"}
    }


def test_wrong_secret_returns_401():
    client = TestClient(_make_app())
    token = _make_token(secret="different-secret")

    resp = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 401
    assert resp.json() == {
        "error": {"code": 401, "message": "Invalid or expired token"}
    }


def test_token_without_exp_returns_401():
    client = TestClient(_make_app())
    token = _make_token(exp_offset=None)

    resp = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 401
    assert resp.json() == {
        "error": {"code": 401, "message": "Invalid or expired token"}
    }


def test_alg_none_unsigned_token_returns_401():
    client = TestClient(_make_app())
    header = _b64url({"alg": "none", "typ": "JWT"})
    payload = _b64url(
        {
            "sub": "11111111-1111-1111-1111-111111111111",
            "role": "system_admin",
            "exp": int(time.time()) + 300,
        }
    )
    unsigned_token = f"{header}.{payload}."

    resp = client.get("/me", headers={"Authorization": f"Bearer {unsigned_token}"})

    assert resp.status_code == 401
    assert resp.json() == {
        "error": {"code": 401, "message": "Invalid or expired token"}
    }


def test_missing_role_claim_returns_401():
    client = TestClient(_make_app())
    token = _make_token(role=None)

    resp = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 401
    assert resp.json() == {
        "error": {"code": 401, "message": "Invalid or expired token"}
    }


def test_unknown_role_returns_403_not_500():
    client = TestClient(_make_app())
    token = _make_token(role="superuser_unknown")

    resp = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 403
    assert resp.json() == {
        "error": {"code": 403, "message": "Not allowed for this role"}
    }


def test_unknown_route_404_and_wrong_method_405_standard_envelope():
    client = TestClient(_make_app())

    resp_404 = client.get("/does-not-exist")
    assert resp_404.status_code == 404
    assert resp_404.json() == {"error": {"code": 404, "message": "Not Found"}}

    resp_405 = client.post("/items")
    assert resp_405.status_code == 405
    assert resp_405.json() == {"error": {"code": 405, "message": "Method Not Allowed"}}


def test_invalid_query_param_returns_422_standard_shape():
    client = TestClient(_make_app())

    resp = client.get("/items?page=not-an-int")

    assert resp.status_code == 422
    body = resp.json()
    assert set(body.keys()) == {"error"}
    assert body["error"]["code"] == 422
    assert "query.page:" in body["error"]["message"]


def test_unhandled_exception_returns_500_standard_shape():
    client = TestClient(_make_app(), raise_server_exceptions=False)

    resp = client.get("/boom")

    assert resp.status_code == 500
    assert resp.json() == {"error": {"code": 500, "message": "Internal server error"}}


def test_openapi_contains_http_bearer_security_scheme():
    client = TestClient(_make_app())

    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    schemes = resp.json()["components"]["securitySchemes"]
    assert "HTTPBearer" in schemes
    assert schemes["HTTPBearer"]["type"] == "http"
    assert schemes["HTTPBearer"]["scheme"] == "bearer"


def test_missing_jwt_secret_raises_runtime_error(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("JWT_SECRET", raising=False)
    client = TestClient(_make_app(), raise_server_exceptions=True)
    token = _make_token()

    with pytest.raises(RuntimeError, match="JWT_SECRET is not set"):
        client.get("/me", headers={"Authorization": f"Bearer {token}"})
