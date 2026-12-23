import os
from enum import Enum
from typing import Any

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


class Role(str, Enum):
    student = "student"
    university = "university"
    company = "company"
    admin = "Admin"
    company_rep = "company_rep"
    company_supervisor = "company_supervisor"
    coordinator = "coordinator"
    faculty_approver = "faculty_approver"
    academic_advisor = "academic_advisor"
    evaluator = "evaluator"
    finance_officer = "finance_officer"
    financial_approver = "financial_approver"
    system_admin = "system_admin"


_VALID_ROLES = {r.value for r in Role}
bearer = HTTPBearer(auto_error=False)


def _get_jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise RuntimeError("JWT_SECRET is not set")
    return secret


def get_current_user(
    cred: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> dict[str, Any]:
    """Decode and validate the Bearer JWT from the Authorization header."""
    if cred is None:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    secret = _get_jwt_secret()
    algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    try:
        payload: dict[str, Any] = jwt.decode(
            cred.credentials,
            secret,
            algorithms=[algorithm],
            options={"require": ["exp", "sub", "role"]},
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if payload.get("role") not in _VALID_ROLES:
        raise HTTPException(status_code=403, detail="Not allowed for this role")

    return payload


def require_role(*roles: Role):
    """FastAPI dependency factory that restricts access to the given roles."""
    allowed = {r.value for r in roles}

    def checker(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
        if user.get("role") not in allowed:
            raise HTTPException(status_code=403, detail="Not allowed for this role")
        return user

    return checker
