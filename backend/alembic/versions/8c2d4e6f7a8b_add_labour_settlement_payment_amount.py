"""add payment amount to labour settlements

Revision ID: 8c2d4e6f7a8b
Revises: 7b1e2c3d4e5f
Create Date: 2026-09-01
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "8c2d4e6f7a8b"
down_revision: Union[str, Sequence[str], None] = "7b1e2c3d4e5f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "labour_settlements",
        sa.Column(
            "payment_amount",
            sa.Numeric(16, 2),
            nullable=False,
            server_default="0.00",
        ),
    )
    op.alter_column(
        "labour_settlements",
        "payment_amount",
        server_default=None,
    )


def downgrade() -> None:
    op.drop_column("labour_settlements", "payment_amount")
