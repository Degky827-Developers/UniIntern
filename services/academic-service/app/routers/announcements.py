import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from uniintern_common.security import Role, require_role

from ..database import get_db
from ..models import AcademicYear, Announcement, Department, Program, University
from ..schemas import (
    AnnouncementCreate,
    AnnouncementOut,
    AnnouncementUpdate,
    PaginatedResponse,
)
from .pagination import paginate

router = APIRouter(prefix="/api/v1/announcements", tags=["announcements"])

_ADMIN_ROLES = require_role(Role.coordinator, Role.system_admin)


def _validate_optional_refs(
    db: Session,
    *,
    department_id: uuid.UUID | None,
    program_id: uuid.UUID | None,
    academic_year_id: uuid.UUID | None,
) -> None:
    if department_id is not None and db.get(Department, department_id) is None:
        raise HTTPException(status_code=404, detail="Department not found")
    if program_id is not None and db.get(Program, program_id) is None:
        raise HTTPException(status_code=404, detail="Program not found")
    if academic_year_id is not None and db.get(AcademicYear, academic_year_id) is None:
        raise HTTPException(status_code=404, detail="Academic year not found")


@router.post("", response_model=AnnouncementOut, status_code=201)
def create_announcement(
    data: AnnouncementCreate,
    current_user: dict = Depends(_ADMIN_ROLES),
    db: Session = Depends(get_db),
):
    if db.get(University, data.university_id) is None:
        raise HTTPException(status_code=404, detail="University not found")
    _validate_optional_refs(
        db,
        department_id=data.department_id,
        program_id=data.program_id,
        academic_year_id=data.academic_year_id,
    )

    published_at = datetime.now(timezone.utc) if data.is_published else None
    announcement = Announcement(
        **data.model_dump(),
        published_by=uuid.UUID(str(current_user["sub"])),
        published_at=published_at,
    )
    db.add(announcement)
    db.commit()
    db.refresh(announcement)
    return announcement


@router.get("", response_model=PaginatedResponse[AnnouncementOut])
def list_announcements(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    university_id: uuid.UUID | None = Query(default=None),
    department_id: uuid.UUID | None = Query(default=None),
    program_id: uuid.UUID | None = Query(default=None),
    is_published: bool | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    db: Session = Depends(get_db),
):
    stmt = select(Announcement).order_by(Announcement.created_at.desc())
    if university_id is not None:
        stmt = stmt.where(Announcement.university_id == university_id)
    if department_id is not None:
        stmt = stmt.where(Announcement.department_id == department_id)
    if program_id is not None:
        stmt = stmt.where(Announcement.program_id == program_id)
    if is_published is not None:
        stmt = stmt.where(Announcement.is_published.is_(is_published))
    if is_active is not None:
        stmt = stmt.where(Announcement.is_active.is_(is_active))
    return paginate(db, stmt, page=page, size=size)


@router.get("/{announcement_id}", response_model=AnnouncementOut)
def get_announcement(announcement_id: uuid.UUID, db: Session = Depends(get_db)):
    announcement = db.get(Announcement, announcement_id)
    if announcement is None:
        raise HTTPException(status_code=404, detail="Announcement not found")
    return announcement


@router.patch("/{announcement_id}", response_model=AnnouncementOut)
def update_announcement(
    announcement_id: uuid.UUID,
    data: AnnouncementUpdate,
    _: dict = Depends(_ADMIN_ROLES),
    db: Session = Depends(get_db),
):
    announcement = db.get(Announcement, announcement_id)
    if announcement is None:
        raise HTTPException(status_code=404, detail="Announcement not found")

    updates = data.model_dump(exclude_unset=True)
    _validate_optional_refs(
        db,
        department_id=updates.get("department_id"),
        program_id=updates.get("program_id"),
        academic_year_id=updates.get("academic_year_id"),
    )

    was_published = announcement.is_published
    for field, value in updates.items():
        setattr(announcement, field, value)

    if not was_published and announcement.is_published and announcement.published_at is None:
        announcement.published_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(announcement)
    return announcement


@router.delete("/{announcement_id}", response_model=AnnouncementOut)
def deactivate_announcement(
    announcement_id: uuid.UUID,
    _: dict = Depends(_ADMIN_ROLES),
    db: Session = Depends(get_db),
):
    announcement = db.get(Announcement, announcement_id)
    if announcement is None:
        raise HTTPException(status_code=404, detail="Announcement not found")
    announcement.is_active = False
    db.commit()
    db.refresh(announcement)
    return announcement
