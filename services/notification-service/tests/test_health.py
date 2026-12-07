import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

os.environ.setdefault("POSTGRES_USER", "uniintern")
os.environ.setdefault("POSTGRES_PASSWORD", "test_password")
os.environ.setdefault("DATABASE_NAME", "test_db")

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.main import app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


def test_health_ok_when_db_reachable():
    mock_conn = MagicMock()
    mock_cm = MagicMock()
    mock_cm.__enter__.return_value = mock_conn
    mock_cm.__exit__.return_value = False

    with patch("app.routers.health.engine.connect", return_value=mock_cm):
        client = TestClient(app)
        resp = client.get("/health")

    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


def test_health_503_when_db_unavailable():
    with patch("app.routers.health.engine.connect", side_effect=RuntimeError("db down")):
        client = TestClient(app)
        resp = client.get("/health")

    assert resp.status_code == 503
    assert resp.json()["database"] == "unavailable"


def test_openapi_and_docs_load():
    client = TestClient(app)
    assert client.get("/openapi.json").status_code == 200
    assert client.get("/docs").status_code == 200


def test_cors_allows_configured_frontend_origin():
    client = TestClient(app)
    resp = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:5173"
