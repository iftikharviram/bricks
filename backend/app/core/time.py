"""UTC time helpers used by the ERP.

The database currently stores naive DateTime columns. ``utcnow()`` therefore
returns a naive datetime whose value is explicitly UTC, avoiding Python 3.13's
``datetime.utcnow()`` deprecation without changing the existing schema.
"""

from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)
