from app.models.saas import SaaSPlan
from app.models.tenant import Tenant
from app.services.saas_service import seed_plans, activate_subscription, feature_allowed, enforce_limit


def test_single_universal_saas_plan(db_session):
    db = db_session
    seed_plans(db)
    plans = db.query(SaaSPlan).filter(SaaSPlan.is_active.is_(True)).all()
    assert [p.code for p in plans] == ['all_features']

    tenant = Tenant(name='SaaS Brick Co', slug='saas-brick-co', plan='all_features', is_active=True)
    db.add(tenant)
    db.flush()
    sub = activate_subscription(db, tenant.id, 'all_features', trial=True)
    db.flush()

    assert sub.status == 'trial'
    for feature in ('production', 'api', 'accounting', 'payroll', 'audit_log', 'advanced_reports'):
        assert feature_allowed(db, tenant.id, feature) is True

    plan = db.get(SaaSPlan, sub.plan_id)
    assert plan.code == 'all_features'
    assert plan.max_users >= 1_000_000

    # There are no product-tier feature/usage limits.
    enforce_limit(db, tenant.id, 'users', 500_000)

    sub.status = 'suspended'
    assert feature_allowed(db, tenant.id, 'production') is False

def test_fixed_monthly_company_fee(db_session):
    db = db_session
    tenant = Tenant(name='Fixed Fee Co', slug='fixed-fee-co', plan='all_features', is_active=True)
    db.add(tenant); db.flush()
    sub = activate_subscription(db, tenant.id, trial=True)
    assert sub.monthly_fee == 0
    assert sub.currency == 'PKR'
    assert sub.auto_renew is True
    assert sub.next_billing_date == sub.trial_ends_on
    # Usage never changes the entitlement: no metered limits exist.
    enforce_limit(db, tenant.id, 'users', 999999999)
