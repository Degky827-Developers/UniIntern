import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import jwt
from fastapi.testclient import TestClient

os.environ.setdefault("POSTGRES_USER", "uniintern")
os.environ.setdefault("POSTGRES_PASSWORD", "test_password")
os.environ.setdefault("DATABASE_NAME", "test_db")
os.environ.setdefault("JWT_SECRET", "academic-service-test-secret-32-bytes")
os.environ.setdefault("JWT_ALGORITHM", "HS256")

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.database import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Announcement, University  # noqa: E402


class FakeAnnouncementSession:
    def __init__(self, *, university=None, announcement=None):
        self.university = university
        self.announcement = announcement
        self.items = [announcement] if announcement is not None else []

    def get(self, model, record_id):
        if model is University and self.university is not None:
            return self.university if self.university.id == record_id else None
        if model is Announcement and self.announcement is not None:
            return self.announcement if self.announcement.id == record_id else None
        return None

    def add(self, obj):
        if getattr(obj, "id", None) is None:
            obj.id = uuid.uuid4()
        now = datetime.now(timezone.utc)
        if getattr(obj, "created_at", None) is None:
            obj.created_at = now
        if getattr(obj, "updated_at", None) is None:
            obj.updated_at = now
        if getattr(obj, "is_active", None) is None:
            obj.is_active = True
        self.announcement = obj
        self.items = [obj]

    def commit(self):
        return None

    def refresh(self, obj):
        return None

    def scalar(self, stmt):
        return len(self.items)

    def scalars(self, stmt):
        return self

    def all(self):
        return self.items


def _token(role: str, sub: uuid.UUID | None = None) -> str:
    return jwt.encode(
        {"sub": str(sub or uuid.uuid4()), "role": role, "exp": 4102444800},
        os.environ["JWT_SECRET"],
        algorithm="HS256",
    )


def test_coordinator_can_create_update_and_deactivate_announcement():
    uni = University(
        id=uuid.uuid4(),
        name="Addis Ababa University",
        code="AAU",
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    session = FakeAnnouncementSession(university=uni)
    app.dependency_overrides[get_db] = lambda: session
    coord_id = uuid.uuid4()
    headers = {"Authorization": f"Bearer {_token('coordinator', coord_id)}"}
    try:
        client = TestClient(app)
        create_resp = client.post(
            "/api/v1/announcements",
            headers=headers,
            json={
                "university_id": str(uni.id),
                "title": "Summer 2026 Internship Registration Open",
                "content": "Apply before May 15.",
                "is_published": True,
            },
        )
        assert create_resp.status_code == 201
        ann_id = create_resp.json()["id"]
        assert create_resp.json()["published_by"] == str(coord_id)
        assert create_resp.json()["published_at"] is not None

        patch_resp = client.patch(
            f"/api/v1/announcements/{ann_id}",
            headers=headers,
            json={"title": "Updated Internship Deadline"},
        )
        assert patch_resp.status_code == 200
        assert patch_resp.json()["title"] == "Updated Internship Deadline"

        del_resp = client.delete(f"/api/v1/announcements/{ann_id}", headers=headers)
        assert del_resp.status_code == 200
        assert del_resp.json()["is_active"] is False
    finally:
        app.dependency_overrides.clear()


def test_student_cannot_write_announcements_but_can_list_and_view():
    now = datetime.now(timezone.utc)
    ann = Announcement(
        id=uuid.uuid4(),
        university_id=uuid.uuid4(),
        department_id=None,
        program_id=None,
        academic_year_id=None,
        title="Internship Orientation",
        content="Room 101 at 9am.",
        published_by=uuid.uuid4(),
        is_published=True,
        published_at=now,
        expires_at=None,
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    app.dependency_overrides[get_db] = lambda: FakeAnnouncementSession(announcement=ann)
    try:
        client = TestClient(app)
        student_headers = {"Authorization": f"Bearer {_token('student')}"}
        assert (
            client.post(
                "/api/v1/announcements",
                headers=student_headers,
                json={
                    "university_id": str(uuid.uuid4()),
                    "title": "Blocked",
                    "content": "Not allowed",
                },
            ).status_code
            == 403
        )
        list_resp = client.get("/api/v1/announcements?page=1&size=20")
        get_resp = client.get(f"/api/v1/announcements/{ann.id}")
    finally:
        app.dependency_overrides.clear()

    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1
    assert get_resp.status_code == 200
    assert get_resp.json()["title"] == "Internship Orientation"
