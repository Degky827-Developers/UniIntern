import logging
import time
from pathlib import Path

import bcrypt
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy import select
from uniintern_common.errors import register_error_handlers

from .config import settings
from .database import SessionLocal
from .models import User
from .routers import auth, health

logger = logging.getLogger("uniintern.http")

app = FastAPI(
    title="UniIntern Authentication API",
    version="0.1.0",
    docs_url=None,
)


def seed_system_admin() -> None:
    if not settings.seed_admin_email or not settings.seed_admin_password:
        return
    if len(settings.seed_admin_password) < 12:
        raise RuntimeError("SEED_ADMIN_PASSWORD must contain at least 12 characters")

    db = SessionLocal()
    try:
        existing = db.scalar(
            select(User).where(User.email == settings.seed_admin_email.strip().lower())
        )
        if existing is not None:
            if existing.role != "system_admin":
                existing.role = "system_admin"
                existing.email_verified = True
                db.commit()
            return

        password_hash = bcrypt.hashpw(
            settings.seed_admin_password.encode("utf-8"),
            bcrypt.gensalt(),
        ).decode("utf-8")
        db.add(
            User(
                email=settings.seed_admin_email.strip().lower(),
                full_name="UniIntern System Administrator",
                password_hash=password_hash,
                role="system_admin",
                is_active=True,
                email_verified=True,
            )
        )
        db.commit()
    finally:
        db.close()


@app.on_event("startup")
async def seed_admin_on_startup() -> None:
    seed_system_admin()


@app.get("/docs", include_in_schema=False)
async def swagger_ui():
    return FileResponse(Path(__file__).with_name("swagger.html"), media_type="text/html")


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs")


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
app.include_router(auth.router)
