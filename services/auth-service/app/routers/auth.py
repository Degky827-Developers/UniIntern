import hashlib
import os
import secrets
import smtplib
import time
import uuid
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

import bcrypt
import jwt
import redis
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from uniintern_common.security import Role, get_current_user, require_role

from ..api_docs import USER_EXAMPLE, error_response, json_response, validation_error
from ..config import settings
from ..database import get_db
from ..models import EmailVerificationToken, RefreshToken, User
from ..schemas import (
    TOKEN_EXAMPLE,
    LoginRequest,
    LoginResponse,
    RegisteredUserResponse,
    RegisterRequest,
    RefreshRequest,
    ResendVerificationRequest,
    ResendVerificationResponse,
    UserRole,
    VerificationResponse,
    VerificationStatusResponse,
    VerificationTokenRequest,
)

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["authentication"],
    responses={500: error_response(500, "Internal server error")},
)
_memory_rate_limits: dict[str, float] = {}
_redis_client: redis.Redis | None = None


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _create_access_token(user: User) -> str:
    now = _utcnow()
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "iat": int(now.timestamp()),
        "exp": int(
            (now + timedelta(minutes=settings.jwt_expire_minutes)).timestamp()
        ),
        "type": "access",
    }
    return jwt.encode(
        payload,
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )


def _create_refresh_token(db: Session, user: User) -> str:
    token = secrets.token_urlsafe(32)
    record = RefreshToken(
        user_id=user.id,
        token_hash=_token_hash(token),
        expires_at=_utcnow()
        + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(record)
    db.flush()
    return token


def _auth_tokens(db: Session, user: User) -> dict[str, object]:
    refresh_token = _create_refresh_token(db, user)
    access_token = _create_access_token(user)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.jwt_expire_minutes * 60,
    }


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


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    summary="Register an account",
    description=(
        "**Public.** Send `email`, `password` and `full_name` as JSON. The optional "
        "`role` query parameter defaults to `student`. Email addresses are lowercased "
        "before checking for duplicates.\n\n"
        "Creates an unverified account and attempts to send a confirmation link. "
        "If the email does not arrive, request a replacement before logging in."
    ),
    responses={
        201: json_response(
            RegisteredUserResponse, "Account created. Verify the email next.", USER_EXAMPLE
        ),
        409: error_response(409, "An account with this email already exists"),
        422: validation_error("body.full_name"),
    },
)
def register(
    payload: RegisterRequest,
    role: UserRole = Query(
        default=UserRole.STUDENT,
        description="Select a public account type. Omit this parameter for a student account.",
    ),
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
        "full_name": user.full_name,
        "role": user.role,
        "email_verified": user.email_verified,
    }


@router.post(
    "/login",
    summary="Log in with email and password",
    description=(
        "**Public.** Submit the registered email and password for an active account. "
        "The email must be verified.\n\n"
        "Success returns `authenticated`, the user profile, an access JWT, and an opaque "
        "refresh token."
    ),
    responses={
        200: json_response(
            LoginResponse,
            "Credentials accepted for a verified account.",
            {
                "authenticated": True,
                "user": {
                    **USER_EXAMPLE,
                    "full_name": USER_EXAMPLE["fullName"],
                    "email_verified": True,
                },
            },
        ),
        401: error_response(
            401, "Invalid email or password", "Invalid credentials or inactive account."
        ),
        403: error_response(403, "Email address is not verified"),
        422: validation_error("body.password"),
    },
)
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

    tokens = _auth_tokens(db, user)
    db.commit()

    return {
        "user": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "email_verified": user.email_verified,
        },
        "authenticated": True,
        **tokens,
    }


@router.post(
    "/refresh",
    summary="Renew authentication tokens",
    description=(
        "Submit an active refresh token. A successful refresh revokes the submitted "
        "token and returns a new access JWT and refresh token."
    ),
)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == _token_hash(payload.refresh_token)
        )
    )
    now = _utcnow()
    expires_at = record.expires_at if record is not None else None
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if record is None or record.revoked or expires_at is None or expires_at <= now:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token",
        )

    user = db.get(User, record.user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token",
        )

    record.revoked = True
    tokens = _auth_tokens(db, user)
    db.commit()

    return {
        "user": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "email_verified": user.email_verified,
        },
        "authenticated": True,
        **tokens,
    }


@router.post(
    "/logout",
    summary="Revoke a refresh token",
)
def logout(
    payload: RefreshRequest,
    user_payload: dict[str, object] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    authenticated_user_id = uuid.UUID(str(user_payload["sub"]))
    record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == _token_hash(payload.refresh_token)
        )
    )
    if record is not None and record.user_id == authenticated_user_id:
        record.revoked = True
        db.commit()
    return {"logged_out": True}


@router.get(
    "/me",
    summary="Get the authenticated user",
)
def me(
    payload: dict[str, object] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = uuid.UUID(str(payload["sub"]))
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="User account is not available")
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "email_verified": user.email_verified,
    }


@router.get(
    "/admin/users",
    summary="List registered users",
)
def list_users(
    current_user: dict[str, object] = Depends(require_role(Role.system_admin)),
    db: Session = Depends(get_db),
):
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    return {
        "items": [
            {
                "id": str(user.id),
                "email": user.email,
                "full_name": user.full_name,
                "role": user.role,
                "is_active": user.is_active,
                "email_verified": user.email_verified,
            }
            for user in users
        ],
        "total": len(users),
    }


@router.post(
    "/verify-email/resend",
    summary="Request a new verification email",
    description=(
        "**Public.** Submit the registered email. For an unverified account, a new link "
        "replaces all earlier links and expires after "
        f"{settings.verification_expire_minutes} minutes.\n\n"
        f"Requests are limited by email and IP address for {settings.verification_resend_seconds} "
        "seconds. Unknown addresses, verified accounts and rate-limited requests receive "
        "the same **200** response. This acknowledgement does not guarantee delivery."
    ),
    responses={
        200: json_response(
            ResendVerificationResponse,
            "Request acknowledged without disclosing whether an account exists.",
            {
                "message": (
                    "If the email is registered and needs verification, "
                    "a confirmation email has been sent."
                )
            },
        ),
        422: validation_error("body.email"),
    },
)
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


@router.get(
    "/verify-email",
    summary="Check a verification link",
    description=(
        "**Public.** Pass the link's `token` as a query parameter. This check leaves the token "
        "unused and the account unchanged. Links expire after "
        f"{settings.verification_expire_minutes} minutes.\n\n"
        "If `confirmation_required` is true, ask the user to confirm before submitting "
        "the same token with **POST**. Invalid, expired, replaced or used links return "
        "**200** with both flags set to false."
    ),
    responses={
        200: {
            "model": VerificationStatusResponse,
            "description": "Link status. Choose an example to see each outcome.",
            "content": {
                "application/json": {
                    "examples": {
                        "valid": {
                            "summary": "Ready for confirmation",
                            "value": {"valid": True, "confirmation_required": True},
                        },
                        "invalid": {
                            "summary": "Invalid, expired, replaced or already used",
                            "value": {"valid": False, "confirmation_required": False},
                        },
                    }
                }
            },
        },
        422: validation_error("query.token"),
    },
)
def verify_email_status(
    token: str = Query(
        ...,
        min_length=1,
        max_length=512,
        description="Copy only the token value from the verification link.",
        openapi_examples={"link": {"summary": "Email link token", "value": TOKEN_EXAMPLE}},
    ),
    db: Session = Depends(get_db),
):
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


@router.post(
    "/verify-email",
    summary="Confirm an email address",
    description=(
        "**Public.** After the user confirms, send the latest link's `token` in a JSON body "
        f"within {settings.verification_expire_minutes} minutes of issue. "
        "Success verifies the email and consumes the single-use token. "
        "The user can now log in."
    ),
    responses={
        200: json_response(
            VerificationResponse,
            "Email verified.",
            {"verified": True, "email": USER_EXAMPLE["email"]},
        ),
        400: error_response(
            400,
            "Invalid or expired verification token",
            "The token is invalid, expired, replaced, already used or has no matching account.",
        ),
        422: validation_error("body.token"),
    },
)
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

