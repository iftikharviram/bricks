"""complete remaining backend: bhatta conversion, party payments, payroll

Revision ID: b7c8d9e0f1a2
Revises: 9d4e5f6a7b8c
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "b7c8d9e0f1a2"
down_revision: Union[str, Sequence[str], None] = "9d4e5f6a7b8c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "bhatta_batches",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("batch_number", sa.String(50), nullable=False),
        sa.Column("batch_date", sa.Date(), nullable=False),
        sa.Column("input_item_id", sa.Integer(), sa.ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("input_quantity", sa.Numeric(16, 2), nullable=False),
        sa.Column("output_item_id", sa.Integer(), sa.ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("output_quantity", sa.Numeric(16, 2), nullable=False),
        sa.Column("wastage_quantity", sa.Numeric(16, 2), nullable=False, server_default="0"),
        sa.Column("status", sa.String(20), nullable=False, server_default="completed"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("batch_number", name="uq_bhatta_batch_number"),
    )
    op.create_index("ix_bhatta_batches_batch_number", "bhatta_batches", ["batch_number"], unique=False)
    op.create_index("ix_bhatta_batches_batch_date", "bhatta_batches", ["batch_date"], unique=False)
    op.create_index("ix_bhatta_batches_status", "bhatta_batches", ["status"], unique=False)

    op.create_table(
        "party_payments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("party_id", sa.Integer(), sa.ForeignKey("parties.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("payment_type", sa.String(30), nullable=False),
        sa.Column("amount", sa.Numeric(16, 2), nullable=False),
        sa.Column("payment_date", sa.Date(), nullable=False),
        sa.Column("payment_method", sa.String(30), nullable=False),
        sa.Column("cash_account_id", sa.Integer(), sa.ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_party_payments_party_id", "party_payments", ["party_id"], unique=False)
    op.create_index("ix_party_payments_payment_type", "party_payments", ["payment_type"], unique=False)
    op.create_index("ix_party_payments_payment_date", "party_payments", ["payment_date"], unique=False)

    op.create_table(
        "payroll_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("party_id", sa.Integer(), sa.ForeignKey("parties.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("payroll_month", sa.Date(), nullable=False),
        sa.Column("gross_salary", sa.Numeric(16, 2), nullable=False),
        sa.Column("paid_amount", sa.Numeric(16, 2), nullable=False, server_default="0"),
        sa.Column("status", sa.String(20), nullable=False, server_default="posted"),
        sa.Column("journal_entry_id", sa.Integer(), sa.ForeignKey("journal_entries.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("employee_id", "payroll_month", name="uq_payroll_employee_month"),
    )
    op.create_index("ix_payroll_records_employee_id", "payroll_records", ["employee_id"], unique=False)
    op.create_index("ix_payroll_records_party_id", "payroll_records", ["party_id"], unique=False)
    op.create_index("ix_payroll_records_payroll_month", "payroll_records", ["payroll_month"], unique=False)
    op.create_index("ix_payroll_records_status", "payroll_records", ["status"], unique=False)

    # New liability/expense accounts used by employee payroll.
    accounts = sa.table(
        "accounts",
        sa.column("code", sa.String), sa.column("name", sa.String),
        sa.column("account_type", sa.String), sa.column("parent_id", sa.Integer),
        sa.column("is_system", sa.Boolean), sa.column("is_active", sa.Boolean),
    )
    conn = op.get_bind()
    # Seed the payroll accounts only where a global chart of accounts already
    # exists (parent codes 2000/5000 present). On a fresh database there are no
    # global accounts and no tenants yet: every tenant receives the complete
    # chart (including 2400/5310) from app.seeds.chart_of_accounts at
    # registration, so these statements become no-ops. created_at is NOT NULL
    # without a server default, so it must be provided explicitly.
    conn.execute(sa.text(
        """
        INSERT INTO accounts (code, name, account_type, parent_id, is_system, is_active, created_at)
        SELECT '2400', 'Employee Payables', 'liability', id, TRUE, TRUE, CURRENT_TIMESTAMP
        FROM accounts
        WHERE code = '2000'
          AND NOT EXISTS (SELECT 1 FROM accounts WHERE code = '2400')
        """
    ))
    conn.execute(sa.text(
        """
        INSERT INTO accounts (code, name, account_type, parent_id, is_system, is_active, created_at)
        SELECT '5310', 'Employee Salary Expense', 'expense', id, TRUE, TRUE, CURRENT_TIMESTAMP
        FROM accounts
        WHERE code = '5000'
          AND NOT EXISTS (SELECT 1 FROM accounts WHERE code = '5310')
        """
    ))


def downgrade() -> None:
    op.drop_index("ix_payroll_records_status", table_name="payroll_records")
    op.drop_index("ix_payroll_records_payroll_month", table_name="payroll_records")
    op.drop_index("ix_payroll_records_party_id", table_name="payroll_records")
    op.drop_index("ix_payroll_records_employee_id", table_name="payroll_records")
    op.drop_table("payroll_records")
    op.drop_index("ix_party_payments_payment_date", table_name="party_payments")
    op.drop_index("ix_party_payments_payment_type", table_name="party_payments")
    op.drop_index("ix_party_payments_party_id", table_name="party_payments")
    op.drop_table("party_payments")
    op.drop_index("ix_bhatta_batches_status", table_name="bhatta_batches")
    op.drop_index("ix_bhatta_batches_batch_date", table_name="bhatta_batches")
    op.drop_index("ix_bhatta_batches_batch_number", table_name="bhatta_batches")
    op.drop_table("bhatta_batches")
