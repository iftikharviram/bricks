from datetime import datetime

from sqlalchemy.orm import Session

from app.core.time import utcnow
from app.models.user import AuditLog


def log_audit(
    db: Session,
    *,
    user_id: int | None = None,
    action: str,
    entity_type: str,
    entity_id: int | None = None,
    details: str | None = None,
) -> AuditLog:
    entry = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        created_at=utcnow(),
    )
    db.add(entry)
    db.flush()
    return entry
