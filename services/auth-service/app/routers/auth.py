import bcrypt
import hashlib
import os
import secrets
import smtplib
import time
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any

import redis
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import EmailVerificationToken, User
from ..schemas import (
    LoginRequest,
    RegisterRequest,
    ResendVerificationRequest,
    UserRole,
    VerificationTokenRequest,
)

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])
_memory_rate_limits: dict[str, float] = {}
_redis_client: redis.Redis | None = None


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _get_redis() -> redis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.Redis.from_url(
            os.getenv("REDIS_URL", "redis://redis:6379/0"),
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
    return _redis_client


def _rate_limit(key: str) -> bool:
    """Return True when a verification-email request is allowed."""
    window = settings.verification_resend_seconds
    redis_key = f"email-verification:{key}"
    try:
        added = _get_redis().set(redis_key, "1", nx=True, ex=window)
        if added:
            return True
        return False
    except redis.RedisError:
        now = time.monotonic()
        expires_at = _memory_rate_limits.get(redis_key)
        if expires_at is not None and expires_at > now:
            return False
        _memory_rate_limits[redis_key] = now + window
        return True


def _create_verification_token(db: Session, user: User) -> str:
    active_tokens = db.scalars(
        select(EmailVerificationToken).where(
            EmailVerificationToken.user_id == user.id,
            EmailVerificationToken.used.is_(False),
        )
    ).all()
    for active_token in active_tokens:
        active_token.used = True

    token = secrets.token_urlsafe(32)
    record = EmailVerificationToken(
        user_id=user.id,
        token_hash=_token_hash(token),
        expires_at=_utcnow() + timedelta(minutes=settings.verification_expire_minutes),
    )
    db.add(record)
    db.flush()
    return token


def _send_verification_email(email: str, token: str) -> None:
    link = f"{settings.email_verification_base_url}?token={token}"
    message = EmailMessage()
    message["Subject"] = "Confirm your UniIntern email"
    message["From"] = settings.smtp_from
    message["To"] = email
    message.set_content(
        "Confirm your UniIntern email address by opening this link and selecting Confirm:\n"
        f"{link}\n\n"
        f"This confirmation link expires in {settings.verification_expire_minutes} minutes."
    )
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=5) as smtp:
        smtp.send_message(message)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    role: UserRole = Query(default=UserRole.STUDENT),
    db: Session = Depends(get_db),
):
    email = payload.email
    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists",
        )

    password_hash = bcrypt.hashpw(
        payload.password.encode("utf-8"),
        bcrypt.gensalt(),
    ).decode("utf-8")

    user = User(
        email=email,
        full_name=payload.resolved_full_name,
        password_hash=password_hash,
        role=role.value,
    )
    db.add(user)
    db.flush()
    verification_token = _create_verification_token(db, user)

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists",
        ) from exc

    try:
        _send_verification_email(user.email, verification_token)
    except (smtplib.SMTPException, OSError):
        pass

    return {
        "id": str(user.id),
        "email": user.email,
        "fullName": user.full_name,
        "role": user.role,
        "email_verified": user.email_verified,
    }


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email))

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    try:
        password_valid = bcrypt.checkpw(
            payload.password.encode("utf-8"),
            user.password_hash.encode("utf-8"),
        )
    except (ValueError, TypeError):
        password_valid = False

    if not password_valid:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    if not user.email_verified:
        raise HTTPException(
            status_code=403,
            detail="Email address is not verified",
        )

    return {
        "user": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "fullName": user.full_name,
            "role": user.role,
            "email_verified": user.email_verified,
        },
        "authenticated": True,
    }


@router.post("/verify-email/resend")
def resend_verification_email(
    payload: ResendVerificationRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    email_key = f"email:{payload.email}"
    ip_key = f"ip:{request.client.host if request.client else 'unknown'}"
    allowed = _rate_limit(email_key) and _rate_limit(ip_key)

    if allowed:
        user = db.scalar(select(User).where(User.email == payload.email))
        if user is not None and not user.email_verified:
            token = _create_verification_token(db, user)
            try:
                db.commit()
                _send_verification_email(user.email, token)
            except (smtplib.SMTPException, OSError):
                db.rollback()

    return {
        "message": "If the email is registered and needs verification, a confirmation email has been sent."
    }


@router.get("/verify-email")
def verify_email_status(token: str = Query(..., min_length=1, max_length=512), db: Session = Depends(get_db)):
    record = db.scalar(
        select(EmailVerificationToken).where(
            EmailVerificationToken.token_hash == _token_hash(token)
        )
    )
    now = _utcnow()
    expires_at = record.expires_at if record is not None else None
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if record is None or record.used or expires_at is None or expires_at <= now:
        return {
            "valid": False,
            "confirmation_required": False,
        }

    return {
        "valid": True,
        "confirmation_required": True,
    }


@router.post("/verify-email")
def verify_email(payload: VerificationTokenRequest, db: Session = Depends(get_db)):
    record = db.scalar(
        select(EmailVerificationToken).where(
            EmailVerificationToken.token_hash == _token_hash(payload.token)
        )
    )
    now = _utcnow()
    expires_at = record.expires_at if record is not None else None
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if record is None or record.used or expires_at is None or expires_at <= now:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired verification token",
        )

    user = db.get(User, record.user_id)
    if user is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid verification token",
        )

    record.used = True
    user.email_verified = True
    db.commit()
    db.refresh(user)

    return {
        "verified": True,
        "email": user.email,
    }

