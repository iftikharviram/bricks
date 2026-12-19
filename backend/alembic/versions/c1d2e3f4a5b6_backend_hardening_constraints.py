from alembic import op

revision = "c1d2e3f4a5b6"
down_revision = "b7c8d9e0f1a2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    constraints = [
        ("journal_entry_lines", "ck_journal_line_debit_nonnegative", "debit >= 0"),
        ("journal_entry_lines", "ck_journal_line_credit_nonnegative", "credit >= 0"),
        ("journal_entry_lines", "ck_journal_line_one_side", "NOT (debit > 0 AND credit > 0)"),
        ("journal_entry_lines", "ck_journal_line_nonzero", "debit > 0 OR credit > 0"),
        ("inventory_items", "ck_inventory_current_stock_nonnegative", "current_stock >= 0"),
        ("inventory_items", "ck_inventory_average_cost_nonnegative", "average_cost >= 0"),
        ("stock_movements", "ck_stock_movement_quantity_positive", "quantity > 0"),
        ("stock_movements", "ck_stock_movement_unit_cost_nonnegative", "unit_cost >= 0"),
        ("stock_movements", "ck_stock_movement_total_cost_nonnegative", "total_cost >= 0"),
        ("sales", "ck_sale_total_positive", "total_amount > 0"),
        ("sales", "ck_sale_paid_nonnegative", "paid_amount >= 0"),
        ("sales", "ck_sale_paid_lte_total", "paid_amount <= total_amount"),
        ("sale_items", "ck_sale_item_quantity_positive", "quantity > 0"),
        ("sale_items", "ck_sale_item_rate_nonnegative", "rate >= 0"),
        ("sale_items", "ck_sale_item_amount_positive", "amount > 0"),
        ("purchases", "ck_purchase_quantity_positive", "quantity > 0"),
        ("purchases", "ck_purchase_rate_nonnegative", "rate >= 0"),
        ("purchases", "ck_purchase_total_positive", "total_amount > 0"),
        ("purchases", "ck_purchase_paid_nonnegative", "paid_amount >= 0"),
        ("purchases", "ck_purchase_paid_lte_total", "paid_amount <= total_amount"),
    ]
    for table, name, condition in constraints:
        op.create_check_constraint(name, table, condition)


def downgrade() -> None:
    constraints = [
        ("purchases", "ck_purchase_paid_lte_total"), ("purchases", "ck_purchase_paid_nonnegative"),
        ("purchases", "ck_purchase_total_positive"), ("purchases", "ck_purchase_rate_nonnegative"),
        ("purchases", "ck_purchase_quantity_positive"), ("sale_items", "ck_sale_item_amount_positive"),
        ("sale_items", "ck_sale_item_rate_nonnegative"), ("sale_items", "ck_sale_item_quantity_positive"),
        ("sales", "ck_sale_paid_lte_total"), ("sales", "ck_sale_paid_nonnegative"),
        ("sales", "ck_sale_total_positive"), ("stock_movements", "ck_stock_movement_total_cost_nonnegative"),
        ("stock_movements", "ck_stock_movement_unit_cost_nonnegative"), ("stock_movements", "ck_stock_movement_quantity_positive"),
        ("inventory_items", "ck_inventory_average_cost_nonnegative"), ("inventory_items", "ck_inventory_current_stock_nonnegative"),
        ("journal_entry_lines", "ck_journal_line_nonzero"), ("journal_entry_lines", "ck_journal_line_one_side"),
        ("journal_entry_lines", "ck_journal_line_credit_nonnegative"), ("journal_entry_lines", "ck_journal_line_debit_nonnegative"),
    ]
    for table, name in constraints:
        op.drop_constraint(name, table, type_="check")
