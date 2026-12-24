import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from uniintern_common.security import Role, require_role

from ..database import get_db
from ..models import University
from ..schemas import PaginatedResponse, UniversityCreate, UniversityOut, UniversityUpdate
from .pagination import paginate

router = APIRouter(prefix="/api/v1/universities", tags=["universities"])

_ADMIN_ROLES = require_role(Role.system_admin, Role.coordinator)


@router.post("", response_model=UniversityOut, status_code=201)
def create_university(
    data: UniversityCreate,
    _: dict = Depends(_ADMIN_ROLES),
    db: Session = Depends(get_db),
):
    university = University(**data.model_dump())
    db.add(university)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="University code already exists") from exc
    db.refresh(university)
    return university


@router.get("", response_model=PaginatedResponse[UniversityOut])
def list_universities(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    is_active: bool | None = Query(default=None),
    db: Session = Depends(get_db),
):
    stmt = select(University).order_by(University.name)
    if is_active is not None:
        stmt = stmt.where(University.is_active.is_(is_active))
    return paginate(db, stmt, page=page, size=size)


@router.get("/{university_id}", response_model=UniversityOut)
def get_university(university_id: uuid.UUID, db: Session = Depends(get_db)):
    university = db.get(University, university_id)
    if university is None:
        raise HTTPException(status_code=404, detail="University not found")
    return university


@router.patch("/{university_id}", response_model=UniversityOut)
def update_university(
    university_id: uuid.UUID,
    data: UniversityUpdate,
    _: dict = Depends(_ADMIN_ROLES),
    db: Session = Depends(get_db),
):
    university = db.get(University, university_id)
    if university is None:
        raise HTTPException(status_code=404, detail="University not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(university, field, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="University code already exists") from exc
    db.refresh(university)
    return university


@router.delete("/{university_id}", response_model=UniversityOut)
def deactivate_university(
    university_id: uuid.UUID,
    _: dict = Depends(_ADMIN_ROLES),
    db: Session = Depends(get_db),
):
    university = db.get(University, university_id)
    if university is None:
        raise HTTPException(status_code=404, detail="University not found")
    university.is_active = False
    db.commit()
    db.refresh(university)
    return university
