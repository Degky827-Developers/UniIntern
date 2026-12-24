from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session


def paginate(
    db: Session,
    stmt: Any,
    *,
    page: int,
    size: int,
) -> dict[str, Any]:
    """Execute a paginated select statement using the standard contract envelope."""
    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = db.scalar(count_stmt) or 0
    items = db.scalars(stmt.limit(size).offset((page - 1) * size)).all()
    return {
        "items": items,
        "total": total,
        "page": page,
        "size": size,
    }
