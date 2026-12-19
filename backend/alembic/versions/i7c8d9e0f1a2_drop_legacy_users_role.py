"""drop legacy users.role column

Roles moved to the memberships/roles tables in d2e3f4a5b6c7, but the old
users.role column was left behind as NOT NULL with no default. The User model
no longer maps it, so every INSERT into users (e.g. register-tenant) fails on
a fresh database with a not-null violation. Nothing reads the column anymore.

Revision ID: i7c8d9e0f1a2
Revises: h6b7c8d9e0f1
"""
from typing import Sequence, Union

from alembic import op

revision: str = "i7c8d9e0f1a2"
down_revision: Union[str, Sequence[str], None] = "h6b7c8d9e0f1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("users", "role")


def downgrade() -> None:
    op.add_column("users", op.sa_column("role", op.sa.String(length=30), nullable=False, server_default="viewer"))
