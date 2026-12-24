import logging
import time

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from uniintern_common.errors import register_error_handlers

from .config import settings
from .routers import (
    academic_years,
    announcements,
    departments,
    health,
    programs,
    students,
    universities,
)

logger = logging.getLogger("uniintern.http")

app = FastAPI(title=f"UniIntern {settings.service_name}", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next) -> Response:
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    logger.info(
        "%s %s -> %s (%.1fms)",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


register_error_handlers(app)
app.include_router(health.router)
app.include_router(universities.router)
app.include_router(departments.router)
app.include_router(programs.router)
app.include_router(academic_years.router)
app.include_router(students.router)
app.include_router(announcements.router)
