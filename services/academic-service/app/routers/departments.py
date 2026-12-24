import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from uniintern_common.security import Role, require_role

from ..database import get_db
from ..models import Department, University
from ..schemas import DepartmentCreate, DepartmentOut, DepartmentUpdate, PaginatedResponse
from .pagination import paginate

router = APIRouter(prefix="/api/v1/departments", tags=["departments"])

_ADMIN_ROLES = require_role(Role.system_admin, Role.coordinator)


@router.post("", response_model=DepartmentOut, status_code=201)
def create_department(
    data: DepartmentCreate,
    _: dict = Depends(_ADMIN_ROLES),
    db: Session = Depends(get_db),
):
    if db.get(University, data.university_id) is None:
        raise HTTPException(status_code=404, detail="University not found")

    department = Department(**data.model_dump())
    db.add(department)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409, detail="Duplicate code or unknown university"
        ) from exc
    db.refresh(department)
    return department


@router.get("", response_model=PaginatedResponse[DepartmentOut])
def list_departments(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    university_id: uuid.UUID | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    db: Session = Depends(get_db),
):
    stmt = select(Department).order_by(Department.name)
    if university_id is not None:
        stmt = stmt.where(Department.university_id == university_id)
    if is_active is not None:
        stmt = stmt.where(Department.is_active.is_(is_active))
    return paginate(db, stmt, page=page, size=size)


@router.get("/{department_id}", response_model=DepartmentOut)
def get_department(department_id: uuid.UUID, db: Session = Depends(get_db)):
    department = db.get(Department, department_id)
    if department is None:
        raise HTTPException(status_code=404, detail="Department not found")
    return department


@router.patch("/{department_id}", response_model=DepartmentOut)
def update_department(
    department_id: uuid.UUID,
    data: DepartmentUpdate,
    _: dict = Depends(_ADMIN_ROLES),
    db: Session = Depends(get_db),
):
    department = db.get(Department, department_id)
    if department is None:
        raise HTTPException(status_code=404, detail="Department not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(department, field, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409, detail="Department code already exists in this university"
        ) from exc
    db.refresh(department)
    return department


@router.delete("/{department_id}", response_model=DepartmentOut)
def deactivate_department(
    department_id: uuid.UUID,
    _: dict = Depends(_ADMIN_ROLES),
    db: Session = Depends(get_db),
):
    department = db.get(Department, department_id)
    if department is None:
        raise HTTPException(status_code=404, detail="Department not found")
    department.is_active = False
    db.commit()
    db.refresh(department)
    return department
