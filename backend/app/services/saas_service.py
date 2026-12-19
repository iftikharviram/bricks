from __future__ import annotations
import json
from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.models.saas import SaaSPlan, Subscription, UsageCounter
from app.models.tenant import Tenant, Membership

DEFAULT_PLANS = [
    dict(
        code="all_features",
        name="All Features",
        description="Single SaaS plan. Every company receives the complete Brick ERP feature set.",
        monthly_price=0,
        max_users=1000000,
        max_employees=1000000,
        max_production_records_month=1000000000,
        max_storage_mb=100000000,
        trial_days=14,
        features=[
            "dashboard", "parties", "labour", "production", "inventory",
            "sales", "purchases", "expenses", "reports", "payroll",
            "accounting", "advanced_reports", "multi_user_roles", "api",
            "audit_log", "priority_support",
        ],
    )
]

ALL_FEATURES = frozenset(DEFAULT_PLANS[0]["features"])

def seed_plans(db: Session) -> None:
    for item in DEFAULT_PLANS:
        row = db.query(SaaSPlan).filter(SaaSPlan.code == item['code']).first()
        if not row:
            row = SaaSPlan(**{k:v for k,v in item.items() if k != 'features'}, features_json=json.dumps(item['features']))
            db.add(row)
    db.flush()

def activate_subscription(db: Session, tenant_id: int, plan_code: str = 'all_features', trial: bool = True) -> Subscription:
    seed_plans(db)
    plan = db.query(SaaSPlan).filter(SaaSPlan.code == plan_code, SaaSPlan.is_active.is_(True)).first()
    if not plan: raise ValueError('Invalid SaaS plan')
    existing = db.query(Subscription).filter(Subscription.tenant_id == tenant_id).first()
    if existing: return existing
    today = date.today()
    trial_end = today + timedelta(days=plan.trial_days) if trial else None
    sub = Subscription(tenant_id=tenant_id, plan_id=plan.id, status='trial' if trial else 'active', started_on=today, trial_ends_on=trial_end, current_period_start=today, current_period_end=today + timedelta(days=30), monthly_fee=plan.monthly_price, currency='PKR', auto_renew=True, next_billing_date=(trial_end or today + timedelta(days=30)))
    db.add(sub); db.flush(); return sub

def get_subscription(db: Session, tenant_id: int):
    sub = db.query(Subscription).filter(Subscription.tenant_id == tenant_id).first()
    if not sub: return None, None
    return sub, db.get(SaaSPlan, sub.plan_id)

def feature_allowed(db: Session, tenant_id: int, feature: str) -> bool:
    """All subscribed tenants have the complete ERP feature set.

    SaaS subscriptions control account status/billing lifecycle, not ERP
    functionality. Feature flags remain available internally for future
    operational toggles, but there are no Starter/Professional/Enterprise
    feature gates.
    """
    sub, _ = get_subscription(db, tenant_id)
    if not sub:
        return False
    if sub.status in {"suspended", "canceled", "expired"}:
        return False
    if sub.status == "trial" and sub.trial_ends_on and date.today() > sub.trial_ends_on:
        return False
    return feature in ALL_FEATURES


def enforce_limit(db: Session, tenant_id: int, metric: str, current_value: int) -> None:
    """No product-tier limits: every company gets the complete ERP.

    This function intentionally remains as a compatibility hook so existing
    service code can call it without changing business logic. Subscription
    status is still enforced.
    """
    sub, _ = get_subscription(db, tenant_id)
    if not sub or sub.status in {"suspended", "canceled", "expired"}:
        raise ValueError("Company subscription is not active")
    return None

def require_feature(feature: str):
    from fastapi import Depends, HTTPException
    from app.core.auth import require_auth
    from app.core.database import get_db
    def dependency(auth=Depends(require_auth), db=Depends(get_db)):
        if not feature_allowed(db, auth[1].tenant_id, feature):
            raise HTTPException(status_code=402, detail=f'Feature not available on current SaaS plan: {feature}')
        return auth[0]
    return dependency
