import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from uniintern_common.security import Role, require_role

from ..database import get_db
from ..models import AcademicYear, University
from ..schemas import (
    AcademicYearCreate,
    AcademicYearOut,
    AcademicYearUpdate,
    PaginatedResponse,
)
from .pagination import paginate

router = APIRouter(prefix="/api/v1/academic-years", tags=["academic-years"])

_ADMIN_ROLES = require_role(Role.system_admin, Role.coordinator)


@router.post("", response_model=AcademicYearOut, status_code=201)
def create_academic_year(
    data: AcademicYearCreate,
    _: dict = Depends(_ADMIN_ROLES),
    db: Session = Depends(get_db),
):
    if db.get(University, data.university_id) is None:
        raise HTTPException(status_code=404, detail="University not found")

    academic_year = AcademicYear(**data.model_dump())
    db.add(academic_year)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Duplicate academic year code or another academic year is already current",
        ) from exc
    db.refresh(academic_year)
    return academic_year


@router.get("", response_model=PaginatedResponse[AcademicYearOut])
def list_academic_years(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    university_id: uuid.UUID | None = Query(default=None),
    is_current: bool | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    db: Session = Depends(get_db),
):
    stmt = select(AcademicYear).order_by(AcademicYear.start_date.desc())
    if university_id is not None:
        stmt = stmt.where(AcademicYear.university_id == university_id)
    if is_current is not None:
        stmt = stmt.where(AcademicYear.is_current.is_(is_current))
    if is_active is not None:
        stmt = stmt.where(AcademicYear.is_active.is_(is_active))
    return paginate(db, stmt, page=page, size=size)


@router.get("/{academic_year_id}", response_model=AcademicYearOut)
def get_academic_year(academic_year_id: uuid.UUID, db: Session = Depends(get_db)):
    academic_year = db.get(AcademicYear, academic_year_id)
    if academic_year is None:
        raise HTTPException(status_code=404, detail="Academic year not found")
    return academic_year


@router.patch("/{academic_year_id}", response_model=AcademicYearOut)
def update_academic_year(
    academic_year_id: uuid.UUID,
    data: AcademicYearUpdate,
    _: dict = Depends(_ADMIN_ROLES),
    db: Session = Depends(get_db),
):
    academic_year = db.get(AcademicYear, academic_year_id)
    if academic_year is None:
        raise HTTPException(status_code=404, detail="Academic year not found")

    updates = data.model_dump(exclude_unset=True)
    effective_start = updates.get("start_date", academic_year.start_date)
    effective_end = updates.get("end_date", academic_year.end_date)
    if effective_end <= effective_start:
        raise HTTPException(status_code=422, detail="end_date must be after start_date")

    for field, value in updates.items():
        setattr(academic_year, field, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Duplicate academic year code or another academic year is already current",
        ) from exc
    db.refresh(academic_year)
    return academic_year


@router.delete("/{academic_year_id}", response_model=AcademicYearOut)
def deactivate_academic_year(
    academic_year_id: uuid.UUID,
    _: dict = Depends(_ADMIN_ROLES),
    db: Session = Depends(get_db),
):
    academic_year = db.get(AcademicYear, academic_year_id)
    if academic_year is None:
        raise HTTPException(status_code=404, detail="Academic year not found")
    academic_year.is_active = False
    db.commit()
    db.refresh(academic_year)
    return academic_year
