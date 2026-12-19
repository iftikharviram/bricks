"""fixed monthly company fee for universal SaaS"""
from alembic import op
import sqlalchemy as sa

revision = 'g5a6b7c8d9e0'
down_revision = 'f4a5b6c7d8e9'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('subscriptions', sa.Column('monthly_fee', sa.Numeric(12, 2), nullable=False, server_default='0'))
    op.add_column('subscriptions', sa.Column('currency', sa.String(length=3), nullable=False, server_default='PKR'))
    op.add_column('subscriptions', sa.Column('auto_renew', sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column('subscriptions', sa.Column('next_billing_date', sa.Date(), nullable=True))
    op.execute("UPDATE subscriptions s SET monthly_fee = COALESCE((SELECT p.monthly_price FROM saas_plans p WHERE p.id=s.plan_id),0), next_billing_date = COALESCE(s.trial_ends_on, s.current_period_end)")
    op.alter_column('subscriptions', 'monthly_fee', server_default=None)
    op.alter_column('subscriptions', 'currency', server_default=None)
    op.alter_column('subscriptions', 'auto_renew', server_default=None)
    op.execute("UPDATE saas_plans SET name='All Features', description='Complete Brick ERP. One fixed monthly company fee; no feature, user, employee, production, or storage limits.' WHERE code='all_features'")
    op.execute("UPDATE tenants SET plan='all_features' WHERE plan IS NULL OR plan <> 'all_features'")


def downgrade():
    op.drop_column('subscriptions', 'next_billing_date')
    op.drop_column('subscriptions', 'auto_renew')
    op.drop_column('subscriptions', 'currency')
    op.drop_column('subscriptions', 'monthly_fee')
