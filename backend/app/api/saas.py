from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import require_auth
from app.models.tenant import Tenant
from app.models.saas import SaaSPlan, Subscription
from app.models.user import User, AuditLog
from app.services.saas_service import seed_plans, activate_subscription, get_subscription

router = APIRouter(prefix='/api/saas', tags=['SaaS'])

def platform_admin(auth=Depends(require_auth)):
    user, _ = auth
    if not user.is_platform_admin: raise HTTPException(403, 'Platform administrator required')
    return user

class CompanyBillingUpdate(BaseModel):
    monthly_fee: float = Field(ge=0)
    currency: str = Field(default="PKR", min_length=3, max_length=3)
    auto_renew: bool = True


@router.get('/plans')
def plans(db: Session = Depends(get_db)):
    seed_plans(db)
    return db.query(SaaSPlan).filter(SaaSPlan.code == 'all_features', SaaSPlan.is_active.is_(True)).all()


@router.get('/subscription')
def subscription(db: Session = Depends(get_db), auth=Depends(require_auth)):
    sub, plan = get_subscription(db, auth[1].tenant_id)
    if not sub:
        raise HTTPException(404, 'Subscription not configured')
    return {
        'subscription': sub,
        'plan': plan,
        'billing_model': 'fixed_monthly_company_fee',
        'features': 'all',
    }


@router.get('/platform/tenants', dependencies=[Depends(platform_admin)])
def list_tenants(db: Session = Depends(get_db)):
    rows = db.query(Tenant).order_by(Tenant.id).all()
    out = []
    for tenant in rows:
        sub, plan = get_subscription(db, tenant.id)
        out.append({
            'id': tenant.id, 'name': tenant.name, 'slug': tenant.slug,
            'is_active': tenant.is_active,
            'subscription_status': sub.status if sub else None,
            'monthly_fee': str(sub.monthly_fee) if sub else '0',
            'currency': sub.currency if sub else 'PKR',
            'next_billing_date': sub.next_billing_date.isoformat() if sub and sub.next_billing_date else None,
            'billing_model': 'fixed_monthly_company_fee',
        })
    return out


@router.patch('/platform/tenants/{tenant_id}/billing', dependencies=[Depends(platform_admin)])
def update_billing(tenant_id: int, data: CompanyBillingUpdate, db: Session = Depends(get_db), auth=Depends(require_auth)):
    tenant = db.get(Tenant, tenant_id)
    if not tenant:
        raise HTTPException(404, 'Tenant not found')
    sub, _ = get_subscription(db, tenant_id)
    if not sub:
        sub = activate_subscription(db, tenant_id, trial=False)
    sub.monthly_fee = data.monthly_fee
    sub.currency = data.currency.upper()
    sub.auto_renew = data.auto_renew
    db.add(AuditLog(tenant_id=tenant_id, user_id=auth[0].id, action='billing_update', entity_type='subscription', entity_id=sub.id, details=f'Fixed monthly company fee updated to {sub.currency} {sub.monthly_fee}'))
    return {'tenant_id': tenant_id, 'monthly_fee': str(sub.monthly_fee), 'currency': sub.currency, 'auto_renew': sub.auto_renew}


@router.post('/platform/tenants/{tenant_id}/activate', dependencies=[Depends(platform_admin)])
def activate_tenant(tenant_id: int, db: Session = Depends(get_db), auth=Depends(require_auth)):
    tenant = db.get(Tenant, tenant_id)
    if not tenant:
        raise HTTPException(404, 'Tenant not found')
    tenant.is_active = True
    sub = activate_subscription(db, tenant_id, trial=False)
    sub.status = 'active'
    sub.next_billing_date = sub.current_period_end
    db.add(AuditLog(tenant_id=tenant_id, user_id=auth[0].id, action='tenant_activate', entity_type='tenant', entity_id=tenant_id, details='Tenant activated'))
    return {'tenant_id': tenant_id, 'status': sub.status, 'billing_model': 'fixed_monthly_company_fee', 'monthly_fee': str(sub.monthly_fee), 'currency': sub.currency}


@router.post('/platform/tenants/{tenant_id}/suspend', dependencies=[Depends(platform_admin)])
def suspend_tenant(tenant_id: int, db: Session = Depends(get_db), auth=Depends(require_auth)):
    tenant = db.get(Tenant, tenant_id)
    if not tenant:
        raise HTTPException(404, 'Tenant not found')
    tenant.is_active = False
    sub = db.query(Subscription).filter(Subscription.tenant_id == tenant_id).first()
    if sub:
        sub.status = 'suspended'
    db.add(AuditLog(tenant_id=tenant_id, user_id=auth[0].id, action='tenant_suspend', entity_type='tenant', entity_id=tenant_id, details='Tenant suspended'))
    return {'tenant_id': tenant_id, 'status': 'suspended'}
