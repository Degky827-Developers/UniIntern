import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from uniintern_common.security import Role, require_role

from ..database import get_db
from ..models import AcademicYear, Department, Program, University
from ..schemas import PaginatedResponse, ProgramCreate, ProgramOut, ProgramUpdate
from .pagination import paginate

router = APIRouter(prefix="/api/v1/programs", tags=["programs"])

_ADMIN_ROLES = require_role(Role.system_admin, Role.coordinator)


def _validate_optional_refs(
    db: Session,
    *,
    department_id: uuid.UUID | None,
    academic_year_id: uuid.UUID | None,
) -> None:
    if department_id is not None and db.get(Department, department_id) is None:
        raise HTTPException(status_code=404, detail="Department not found")
    if academic_year_id is not None and db.get(AcademicYear, academic_year_id) is None:
        raise HTTPException(status_code=404, detail="Academic year not found")


@router.post("", response_model=ProgramOut, status_code=201)
def create_program(
    data: ProgramCreate,
    _: dict = Depends(_ADMIN_ROLES),
    db: Session = Depends(get_db),
):
    if db.get(University, data.university_id) is None:
        raise HTTPException(status_code=404, detail="University not found")
    _validate_optional_refs(
        db,
        department_id=data.department_id,
        academic_year_id=data.academic_year_id,
    )

    program = Program(**data.model_dump())
    db.add(program)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409, detail="Program code already exists in this university"
        ) from exc
    db.refresh(program)
    return program


@router.get("", response_model=PaginatedResponse[ProgramOut])
def list_programs(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    university_id: uuid.UUID | None = Query(default=None),
    department_id: uuid.UUID | None = Query(default=None),
    academic_year_id: uuid.UUID | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    db: Session = Depends(get_db),
):
    stmt = select(Program).order_by(Program.start_date.desc(), Program.name)
    if university_id is not None:
        stmt = stmt.where(Program.university_id == university_id)
    if department_id is not None:
        stmt = stmt.where(Program.department_id == department_id)
    if academic_year_id is not None:
        stmt = stmt.where(Program.academic_year_id == academic_year_id)
    if is_active is not None:
        stmt = stmt.where(Program.is_active.is_(is_active))
    return paginate(db, stmt, page=page, size=size)


@router.get("/{program_id}", response_model=ProgramOut)
def get_program(program_id: uuid.UUID, db: Session = Depends(get_db)):
    program = db.get(Program, program_id)
    if program is None:
        raise HTTPException(status_code=404, detail="Program not found")
    return program


@router.patch("/{program_id}", response_model=ProgramOut)
def update_program(
    program_id: uuid.UUID,
    data: ProgramUpdate,
    _: dict = Depends(_ADMIN_ROLES),
    db: Session = Depends(get_db),
):
    program = db.get(Program, program_id)
    if program is None:
        raise HTTPException(status_code=404, detail="Program not found")

    updates = data.model_dump(exclude_unset=True)
    effective_start = updates.get("start_date", program.start_date)
    effective_end = updates.get("end_date", program.end_date)
    if effective_end <= effective_start:
        raise HTTPException(status_code=422, detail="end_date must be after start_date")

    _validate_optional_refs(
        db,
        department_id=updates.get("department_id"),
        academic_year_id=updates.get("academic_year_id"),
    )

    for field, value in updates.items():
        setattr(program, field, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409, detail="Program code already exists in this university"
        ) from exc
    db.refresh(program)
    return program


@router.delete("/{program_id}", response_model=ProgramOut)
def deactivate_program(
    program_id: uuid.UUID,
    _: dict = Depends(_ADMIN_ROLES),
    db: Session = Depends(get_db),
):
    program = db.get(Program, program_id)
    if program is None:
        raise HTTPException(status_code=404, detail="Program not found")
    program.is_active = False
    db.commit()
    db.refresh(program)
    return program
