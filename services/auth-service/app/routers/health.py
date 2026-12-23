from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text

from ..api_docs import json_response
from ..config import settings
from ..database import engine
from ..schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    summary="Check service health",
    description=(
        "**Public.** Send a GET request without parameters or a body to check whether "
        "the service can reach its database."
    ),
    responses={
        200: json_response(
            HealthResponse,
            "Service and database are available.",
            {"status": "ok", "service": settings.service_name, "database": "ok"},
        ),
        503: json_response(
            HealthResponse,
            "Database unavailable.",
            {"status": "error", "service": settings.service_name, "database": "unavailable"},
        ),
    },
)
def health() -> JSONResponse:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "service": settings.service_name,
                "database": "unavailable",
            },
        )

    return JSONResponse(
        status_code=200,
        content={
            "status": "ok",
            "service": settings.service_name,
            "database": "ok",
        },
    )
