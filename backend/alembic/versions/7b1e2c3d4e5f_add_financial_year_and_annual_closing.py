"""add financial years and annual closing snapshots

Revision ID: 7b1e2c3d4e5f
Revises: 5303b905ccb6
Create Date: 2026-09-01
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "7b1e2c3d4e5f"
down_revision: Union[str, Sequence[str], None] = "5303b905ccb6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "financial_years",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("closed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_financial_years_start_date", "financial_years", ["start_date"])
    op.create_index("ix_financial_years_end_date", "financial_years", ["end_date"])
    op.create_index("ix_financial_years_status", "financial_years", ["status"])

    op.create_table(
        "annual_closings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("financial_year_id", sa.Integer(), nullable=False),
        sa.Column("total_revenue", sa.Numeric(16, 2), nullable=False),
        sa.Column("total_expenses", sa.Numeric(16, 2), nullable=False),
        sa.Column("net_profit", sa.Numeric(16, 2), nullable=False),
        sa.Column("cash_balance", sa.Numeric(16, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["financial_year_id"], ["financial_years.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("financial_year_id"),
    )
    op.create_index("ix_annual_closings_financial_year_id", "annual_closings", ["financial_year_id"])

    op.create_table(
        "annual_closing_balances",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("annual_closing_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("party_id", sa.Integer(), nullable=True),
        sa.Column("debit_total", sa.Numeric(16, 2), nullable=False),
        sa.Column("credit_total", sa.Numeric(16, 2), nullable=False),
        sa.Column("balance", sa.Numeric(16, 2), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["annual_closing_id"], ["annual_closings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["party_id"], ["parties.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "annual_closing_id", "account_id", "party_id",
            name="uq_annual_closing_account_party",
        ),
    )
    op.create_index("ix_annual_closing_balances_annual_closing_id", "annual_closing_balances", ["annual_closing_id"])
    op.create_index("ix_annual_closing_balances_account_id", "annual_closing_balances", ["account_id"])
    op.create_index("ix_annual_closing_balances_party_id", "annual_closing_balances", ["party_id"])


def downgrade() -> None:
    op.drop_index("ix_annual_closing_balances_party_id", table_name="annual_closing_balances")
    op.drop_index("ix_annual_closing_balances_account_id", table_name="annual_closing_balances")
    op.drop_index("ix_annual_closing_balances_annual_closing_id", table_name="annual_closing_balances")
    op.drop_table("annual_closing_balances")
    op.drop_index("ix_annual_closings_financial_year_id", table_name="annual_closings")
    op.drop_table("annual_closings")
    op.drop_index("ix_financial_years_status", table_name="financial_years")
    op.drop_index("ix_financial_years_end_date", table_name="financial_years")
    op.drop_index("ix_financial_years_start_date", table_name="financial_years")
    op.drop_table("financial_years")
