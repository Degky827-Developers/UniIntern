import os
import sys
from pathlib import Path

os.environ.setdefault("POSTGRES_USER", "uniintern")
os.environ.setdefault("POSTGRES_PASSWORD", "test_password")
os.environ.setdefault("DATABASE_NAME", "test_db")

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.models import User  # noqa: E402
from sqlalchemy import inspect  # noqa: E402


def test_user_model_has_authentication_fields():
    table = inspect(User).local_table

    assert "email" in table.c
    assert "password_hash" in table.c
    assert "role" in table.c
    assert "email_verified" in table.c
    assert "is_active" in table.c


def test_user_email_and_role_are_indexed_and_email_is_unique():
    table = User.__table__

    assert table.c.email.unique
    assert any(index.unique for index in table.indexes if "email" in index.columns)
    assert any(column.name == "role" for index in table.indexes for column in index.columns)
