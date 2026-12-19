"""make SaaS single-plan with all features available to every company"""
from alembic import op
import sqlalchemy as sa

revision = 'f4a5b6c7d8e9'
down_revision = 'e3f4a5b6c7d8'
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()
    conn.execute(sa.text("""
        INSERT INTO saas_plans
            (code, name, description, monthly_price, max_users, max_employees,
             max_production_records_month, max_storage_mb, trial_days, is_active,
             features_json)
        VALUES
            ('all_features', 'All Features',
             'Single SaaS plan. Every company receives the complete Brick ERP feature set.',
             0, 1000000, 1000000, 1000000000, 100000000, 14, TRUE,
             '["dashboard","parties","labour","production","inventory","sales","purchases","expenses","reports","payroll","accounting","advanced_reports","multi_user_roles","api","audit_log","priority_support"]')
        ON CONFLICT (code) DO UPDATE SET
            name = EXCLUDED.name,
            description = EXCLUDED.description,
            max_users = EXCLUDED.max_users,
            max_employees = EXCLUDED.max_employees,
            max_production_records_month = EXCLUDED.max_production_records_month,
            max_storage_mb = EXCLUDED.max_storage_mb,
            is_active = TRUE,
            features_json = EXCLUDED.features_json
    """))
    conn.execute(sa.text("""
        UPDATE subscriptions
        SET plan_id = (SELECT id FROM saas_plans WHERE code='all_features'),
            status = CASE WHEN status IN ('suspended','canceled','expired') THEN status ELSE 'active' END
    """))
    conn.execute(sa.text("UPDATE tenants SET plan='all_features'"))
    # Legacy tiers remain in the table for historical FK safety but are no
    # longer active/exposed as customer-facing subscription plans.
    conn.execute(sa.text("UPDATE saas_plans SET is_active=FALSE WHERE code IN ('starter','professional','enterprise')"))


def downgrade():
    conn = op.get_bind()
    conn.execute(sa.text("UPDATE saas_plans SET is_active=TRUE WHERE code IN ('starter','professional','enterprise')"))
    conn.execute(sa.text("UPDATE tenants SET plan='starter'"))
    conn.execute(sa.text("""
        UPDATE subscriptions
        SET plan_id=(SELECT id FROM saas_plans WHERE code='starter')
    """))
    conn.execute(sa.text("DELETE FROM saas_plans WHERE code='all_features'"))
