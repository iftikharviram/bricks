"""add SaaS tenancy, RBAC and secure authentication

Revision ID: d2e3f4a5b6c7
Revises: c1d2e3f4a5b6
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "d2e3f4a5b6c7"
down_revision: Union[str, Sequence[str], None] = "c1d2e3f4a5b6"
branch_labels = None
depends_on = None

TENANT_TABLES = [
    "accounts", "journal_entries", "journal_entry_lines", "parties", "party_roles",
    "labourers", "labour_rates", "labour_groups", "labour_group_memberships",
    "jamadaar_commission_rates", "labour_advances", "labour_adjustments",
    "jamadaar_commissions", "labour_payments", "employees", "employee_salary_history",
    "payroll_records", "production_circles", "production_records", "labour_settlements",
    "expense_categories", "expenses", "customers", "suppliers", "sales", "sale_items",
    "purchases", "inventory_items", "stock_movements", "financial_years", "annual_closings",
    "annual_closing_balances", "bhatta_batches", "party_payments", "audit_logs",
]

PERMISSIONS = {
    "parties.read": "View parties", "parties.write": "Create and modify parties",
    "labour.read": "View labour and khata", "labour.write": "Manage labour and settlements",
    "production.read": "View production", "production.write": "Manage production and bhatta",
    "accounting.read": "View accounting and cash book", "accounting.write": "Create and modify accounting entries",
    "expenses.read": "View expenses", "expenses.write": "Manage expenses",
    "employees.read": "View employees", "employees.write": "Manage employees",
    "sales.read": "View sales and purchases", "sales.write": "Manage sales and purchases",
    "inventory.read": "View inventory", "inventory.write": "Manage inventory",
    "payroll.read": "View payroll", "payroll.write": "Process payroll",
    "payments.read": "View payments", "payments.write": "Record payments",
    "reports.read": "View reports", "users.read": "View tenant users", "users.write": "Manage tenant users and roles",
    "settings.write": "Manage tenant settings",
}

ROLE_PERMISSIONS = {
    "owner": list(PERMISSIONS),
    "admin": list(PERMISSIONS),
    "accountant": ["parties.read", "parties.write", "accounting.read", "accounting.write", "expenses.read", "expenses.write", "sales.read", "sales.write", "inventory.read", "payments.read", "payments.write", "reports.read", "labour.read", "payroll.read"],
    "manager": [p for p in PERMISSIONS if p.endswith(".read")] + ["production.write", "labour.write", "sales.write", "inventory.write", "expenses.write", "payments.write"],
    "clerk": ["parties.read", "parties.write", "labour.read", "labour.write", "production.read", "production.write", "sales.read", "sales.write", "inventory.read", "inventory.write", "expenses.read", "expenses.write", "reports.read"],
    "cashier": ["parties.read", "payments.read", "payments.write", "sales.read", "reports.read", "accounting.read"],
    "hr": ["employees.read", "employees.write", "payroll.read", "payroll.write", "parties.read", "reports.read"],
    "production": ["labour.read", "labour.write", "production.read", "production.write", "inventory.read", "inventory.write", "reports.read"],
    "viewer": [p for p in PERMISSIONS if p.endswith(".read")],
}


def upgrade() -> None:
    op.create_table(
        "tenants",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("slug", sa.String(80), nullable=False),
        sa.Column("plan", sa.String(30), nullable=False, server_default="starter"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_tenants_slug", "tenants", ["slug"], unique=True)

    for table in TENANT_TABLES:
        op.add_column(table, sa.Column("tenant_id", sa.Integer(), nullable=True))
        op.create_index(f"ix_{table}_tenant_id", table, ["tenant_id"], unique=False)
        op.create_foreign_key(f"fk_{table}_tenant_id", table, "tenants", ["tenant_id"], ["id"], ondelete="RESTRICT")

    op.add_column("users", sa.Column("is_platform_admin", sa.Boolean(), nullable=False, server_default=sa.false()))

    op.create_table(
        "permissions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(80), nullable=False),
        sa.Column("description", sa.String(250), nullable=False),
    )
    op.create_index("ix_permissions_code", "permissions", ["code"], unique=True)

    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tenant_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("description", sa.String(250), nullable=True),
        sa.Column("is_system", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("tenant_id", "name", name="uq_role_tenant_name"),
    )
    op.create_index("ix_roles_tenant_id", "roles", ["tenant_id"])

    op.create_table(
        "role_permissions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tenant_id", sa.Integer(), nullable=True),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("permission_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["permission_id"], ["permissions.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("tenant_id", "role_id", "permission_id", name="uq_role_permission"),
    )
    op.create_index("ix_role_permissions_tenant_id", "role_permissions", ["tenant_id"])

    op.create_table(
        "memberships",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tenant_id", sa.Integer(), nullable=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("tenant_id", "user_id", name="uq_membership_tenant_user"),
    )
    op.create_index("ix_memberships_tenant_id", "memberships", ["tenant_id"])
    op.create_index("ix_memberships_user_id", "memberships", ["user_id"])

    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(128), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_refresh_tokens_token_hash", "refresh_tokens", ["token_hash"], unique=True)
    op.create_index("ix_refresh_tokens_tenant_id", "refresh_tokens", ["tenant_id"])

    # Legacy data becomes one isolated tenant. Existing user.role values are
    # preserved only for migration mapping into the new membership system.
    conn = op.get_bind()
    conn.execute(sa.text("INSERT INTO tenants (name, slug, plan, is_active, created_at) VALUES (:n, :s, 'legacy', true, CURRENT_TIMESTAMP)"), {"n": "Legacy Brick Company", "s": "legacy"})
    legacy_id = conn.execute(sa.text("SELECT id FROM tenants WHERE slug='legacy'")).scalar_one()
    for table in TENANT_TABLES:
        conn.execute(sa.text(f"UPDATE {table} SET tenant_id=:tid WHERE tenant_id IS NULL"), {"tid": legacy_id})

    for code, description in PERMISSIONS.items():
        conn.execute(sa.text("INSERT INTO permissions (code, description) VALUES (:c, :d)"), {"c": code, "d": description})

    role_ids = {}
    for role_name in ROLE_PERMISSIONS:
        role_id = conn.execute(sa.text("INSERT INTO roles (tenant_id, name, is_system, is_active) VALUES (:tid, :name, true, true) RETURNING id"), {"tid": legacy_id, "name": role_name}).scalar_one()
        role_ids[role_name] = role_id
        for code in ROLE_PERMISSIONS[role_name]:
            pid = conn.execute(sa.text("SELECT id FROM permissions WHERE code=:c"), {"c": code}).scalar_one()
            conn.execute(sa.text("INSERT INTO role_permissions (tenant_id, role_id, permission_id) VALUES (:tid, :rid, :pid)"), {"tid": legacy_id, "rid": role_id, "pid": pid})

    users = conn.execute(sa.text("SELECT id, role FROM users"))
    for uid, old_role in users:
        mapped = old_role if old_role in role_ids else "viewer"
        conn.execute(sa.text("INSERT INTO memberships (tenant_id, user_id, role_id) VALUES (:tid, :uid, :rid) ON CONFLICT DO NOTHING"), {"tid": legacy_id, "uid": uid, "rid": role_ids[mapped]})

    # Tenant-local natural keys. The journal entry number remains globally unique.
    conn.execute(sa.text("DROP INDEX IF EXISTS ix_accounts_code"))
    conn.execute(sa.text("DROP INDEX IF EXISTS ix_production_circles_circle_number"))
    conn.execute(sa.text("ALTER TABLE expense_categories DROP CONSTRAINT IF EXISTS expense_categories_name_key"))
    conn.execute(sa.text("ALTER TABLE inventory_items DROP CONSTRAINT IF EXISTS inventory_items_name_key"))
    conn.execute(sa.text("ALTER TABLE financial_years DROP CONSTRAINT IF EXISTS financial_years_name_key"))
    conn.execute(sa.text("CREATE UNIQUE INDEX IF NOT EXISTS uq_account_tenant_code ON accounts (tenant_id, code)"))
    conn.execute(sa.text("CREATE UNIQUE INDEX IF NOT EXISTS uq_circle_tenant_number ON production_circles (tenant_id, circle_number)"))
    conn.execute(sa.text("CREATE UNIQUE INDEX IF NOT EXISTS uq_expense_category_tenant_name ON expense_categories (tenant_id, name)"))
    conn.execute(sa.text("CREATE UNIQUE INDEX IF NOT EXISTS uq_inventory_tenant_name ON inventory_items (tenant_id, name)"))
    conn.execute(sa.text("CREATE UNIQUE INDEX IF NOT EXISTS uq_financial_year_tenant_name ON financial_years (tenant_id, name)"))

    # PostgreSQL RLS is the database-level backstop for tenant isolation.
    if conn.dialect.name == "postgresql":
        for table in TENANT_TABLES:
            conn.execute(sa.text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
            conn.execute(sa.text(
                f"CREATE POLICY tenant_isolation_{table} ON {table} "
                "USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::integer) "
                "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::integer)"
            ))


def downgrade() -> None:
    for table in reversed(TENANT_TABLES):
        op.drop_constraint(f"fk_{table}_tenant_id", table, type_="foreignkey")
        op.drop_index(f"ix_{table}_tenant_id", table_name=table)
        op.drop_column(table, "tenant_id")
    op.drop_column("users", "is_platform_admin")
    op.drop_table("refresh_tokens")
    op.drop_table("memberships")
    op.drop_table("role_permissions")
    op.drop_table("roles")
    op.drop_index("ix_permissions_code", table_name="permissions")
    op.drop_table("permissions")
    op.drop_index("ix_tenants_slug", table_name="tenants")
    conn = op.get_bind()
    if conn.dialect.name == "postgresql":
        for table in TENANT_TABLES:
            conn.execute(sa.text(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table}"))
            conn.execute(sa.text(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY"))
    op.drop_table("tenants")
