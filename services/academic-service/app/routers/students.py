import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from uniintern_common.security import Role, require_role

from ..crypto import decrypt_account_number, encrypt_account_number, mask_account_number
from ..database import get_db
from ..models import Department, StudentProfile
from ..schemas import (
    BankDetailsOut,
    BankDetailsUpdate,
    PaginatedResponse,
    StudentAcademicRecordUpdate,
    StudentProfileOut,
    StudentProfileUpdate,
)

router = APIRouter(prefix="/api/v1/students", tags=["students"])

_STUDENT_ONLY = require_role(Role.student)
_COORDINATOR_OR_ADMIN = require_role(Role.coordinator, Role.system_admin)


def _to_bank_details_out(profile: StudentProfile) -> BankDetailsOut:
    masked: str | None = None
    if profile.bank_account_number_encrypted:
        plain = decrypt_account_number(profile.bank_account_number_encrypted)
        masked = mask_account_number(plain)
    return BankDetailsOut(
        bank_name=profile.bank_name,
        account_holder=profile.bank_account_holder,
        masked_account_number=masked,
    )


def _to_profile_out(profile: StudentProfile) -> StudentProfileOut:
    return StudentProfileOut(
        id=profile.id,
        student_id=profile.student_id,
        department_id=profile.department_id,
        year=profile.year,
        gpa=float(profile.gpa) if profile.gpa is not None else None,
        is_academic_verified=profile.is_academic_verified,
        phone=profile.phone,
        skills=list(profile.skills or []),
        cv_url=profile.cv_url,
        bank_details=_to_bank_details_out(profile),
        is_active=profile.is_active,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.get("/me/profile", response_model=StudentProfileOut)
def get_my_profile(
    current_user: dict = Depends(_STUDENT_ONLY),
    db: Session = Depends(get_db),
):
    student_id = uuid.UUID(str(current_user["sub"]))
    profile = db.scalar(select(StudentProfile).where(StudentProfile.student_id == student_id))
    if profile is None:
        raise HTTPException(status_code=404, detail="Student profile not found")
    return _to_profile_out(profile)


@router.put("/me/profile", response_model=StudentProfileOut)
def upsert_my_profile(
    data: StudentProfileUpdate,
    current_user: dict = Depends(_STUDENT_ONLY),
    db: Session = Depends(get_db),
):
    updates = data.model_dump(exclude_unset=True)
    if "gpa" in updates or "is_academic_verified" in updates:
        raise HTTPException(
            status_code=403,
            detail="GPA and academic verification status are read-only for students",
        )

    student_id = uuid.UUID(str(current_user["sub"]))
    profile = db.scalar(select(StudentProfile).where(StudentProfile.student_id == student_id))

    if profile is not None and profile.is_academic_verified:
        if "department_id" in updates or "year" in updates:
            raise HTTPException(
                status_code=403,
                detail="Verified academic fields cannot be edited by students",
            )

    department_id = updates.get("department_id")
    if department_id is not None and db.get(Department, department_id) is None:
        raise HTTPException(status_code=404, detail="Department not found")

    if profile is None:
        profile = StudentProfile(student_id=student_id, skills=[])
        db.add(profile)

    for field, value in updates.items():
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    return _to_profile_out(profile)


@router.put("/me/bank-details", response_model=BankDetailsOut)
def upsert_my_bank_details(
    data: BankDetailsUpdate,
    current_user: dict = Depends(_STUDENT_ONLY),
    db: Session = Depends(get_db),
):
    student_id = uuid.UUID(str(current_user["sub"]))
    profile = db.scalar(select(StudentProfile).where(StudentProfile.student_id == student_id))
    if profile is None:
        profile = StudentProfile(student_id=student_id, skills=[])
        db.add(profile)

    profile.bank_name = data.bank_name
    profile.bank_account_holder = data.account_holder
    profile.bank_account_number_encrypted = encrypt_account_number(data.account_number)

    db.commit()
    db.refresh(profile)
    return _to_bank_details_out(profile)


@router.get("", response_model=PaginatedResponse[StudentProfileOut])
def list_student_profiles(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    department_id: uuid.UUID | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    _: dict = Depends(_COORDINATOR_OR_ADMIN),
    db: Session = Depends(get_db),
):
    stmt = select(StudentProfile).order_by(StudentProfile.created_at.desc())
    if department_id is not None:
        stmt = stmt.where(StudentProfile.department_id == department_id)
    if is_active is not None:
        stmt = stmt.where(StudentProfile.is_active.is_(is_active))

    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = db.scalar(count_stmt) or 0
    rows = db.scalars(stmt.limit(size).offset((page - 1) * size)).all()
    return {
        "items": [_to_profile_out(row) for row in rows],
        "total": total,
        "page": page,
        "size": size,
    }


@router.get("/{student_id}", response_model=StudentProfileOut)
def get_student_profile(
    student_id: uuid.UUID,
    _: dict = Depends(_COORDINATOR_OR_ADMIN),
    db: Session = Depends(get_db),
):
    profile = db.scalar(select(StudentProfile).where(StudentProfile.student_id == student_id))
    if profile is None:
        raise HTTPException(status_code=404, detail="Student profile not found")
    return _to_profile_out(profile)


@router.patch("/{student_id}/academic-record", response_model=StudentProfileOut)
def update_student_academic_record(
    student_id: uuid.UUID,
    data: StudentAcademicRecordUpdate,
    _: dict = Depends(_COORDINATOR_OR_ADMIN),
    db: Session = Depends(get_db),
):
    updates = data.model_dump(exclude_unset=True)
    if "department_id" in updates and updates["department_id"] is not None:
        if db.get(Department, updates["department_id"]) is None:
            raise HTTPException(status_code=404, detail="Department not found")

    profile = db.scalar(select(StudentProfile).where(StudentProfile.student_id == student_id))
    if profile is None:
        profile = StudentProfile(student_id=student_id, skills=[])
        db.add(profile)

    for field, value in updates.items():
        if field == "gpa" and value is not None:
            setattr(profile, field, Decimal(str(value)))
        else:
            setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    return _to_profile_out(profile)
