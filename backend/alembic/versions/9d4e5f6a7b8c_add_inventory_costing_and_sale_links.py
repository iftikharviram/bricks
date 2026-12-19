"""add inventory costing and sale/purchase inventory links

Revision ID: 9d4e5f6a7b8c
Revises: 8c2d4e6f7a8b
"""
from alembic import op
import sqlalchemy as sa

revision = "9d4e5f6a7b8c"
down_revision = "8c2d4e6f7a8b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(sa.text("""
        INSERT INTO accounts (code, name, account_type, parent_id, is_system, is_active)
        SELECT '5900', 'Cost of Goods Sold', 'expense', id, TRUE, TRUE
        FROM accounts
        WHERE code = '5000'
          AND NOT EXISTS (SELECT 1 FROM accounts WHERE code = '5900')
    """))
    op.add_column(
        "inventory_items",
        sa.Column("average_cost", sa.Numeric(16, 2), nullable=False, server_default="0.00"),
    )
    op.add_column(
        "stock_movements",
        sa.Column("unit_cost", sa.Numeric(16, 2), nullable=False, server_default="0.00"),
    )
    op.add_column(
        "stock_movements",
        sa.Column("total_cost", sa.Numeric(16, 2), nullable=False, server_default="0.00"),
    )
    op.add_column("sale_items", sa.Column("inventory_item_id", sa.Integer(), nullable=True))
    op.create_index("ix_sale_items_inventory_item_id", "sale_items", ["inventory_item_id"])
    op.create_foreign_key(
        "fk_sale_items_inventory_item_id_inventory_items",
        "sale_items",
        "inventory_items",
        ["inventory_item_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.add_column("purchases", sa.Column("inventory_item_id", sa.Integer(), nullable=True))
    op.create_index("ix_purchases_inventory_item_id", "purchases", ["inventory_item_id"])
    op.create_foreign_key(
        "fk_purchases_inventory_item_id_inventory_items",
        "purchases",
        "inventory_items",
        ["inventory_item_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    op.drop_constraint("fk_purchases_inventory_item_id_inventory_items", "purchases", type_="foreignkey")
    op.drop_index("ix_purchases_inventory_item_id", table_name="purchases")
    op.drop_column("purchases", "inventory_item_id")
    op.drop_constraint("fk_sale_items_inventory_item_id_inventory_items", "sale_items", type_="foreignkey")
    op.drop_index("ix_sale_items_inventory_item_id", table_name="sale_items")
    op.drop_column("sale_items", "inventory_item_id")
    op.drop_column("stock_movements", "total_cost")
    op.drop_column("stock_movements", "unit_cost")
    op.drop_column("inventory_items", "average_cost")
    op.execute(sa.text("DELETE FROM accounts WHERE code = '5900'"))
