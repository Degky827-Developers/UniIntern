import os
from enum import Enum
from typing import Any

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


class Role(str, Enum):
    student = "student"
    company_rep = "company_rep"
    company_supervisor = "company_supervisor"
    coordinator = "coordinator"
    faculty_approver = "faculty_approver"
    academic_advisor = "academic_advisor"
    evaluator = "evaluator"
    finance_officer = "finance_officer"
    financial_approver = "financial_approver"
    system_admin = "system_admin"


bearer = HTTPBearer()


def get_current_user(
    cred: HTTPAuthorizationCredentials = Depends(bearer),
) -> dict[str, Any]:
    """Decode and validate the Bearer JWT from the Authorization header."""
    try:
        payload: dict[str, Any] = jwt.decode(
            cred.credentials,
            os.environ["JWT_SECRET"],
            algorithms=[os.getenv("JWT_ALGORITHM", "HS256")],
        )
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return payload


def require_role(*roles: Role):
    """FastAPI dependency factory that restricts access to the given roles."""
    allowed = {r.value for r in roles}

    def checker(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
        if user.get("role") not in allowed:
            raise HTTPException(status_code=403, detail="Not allowed for this role")
        return user

    return checker
