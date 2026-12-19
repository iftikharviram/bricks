from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import require_auth, require_permission
from app.core.database import get_db
from app.models.tenant import Tenant
from app.models.user import AuditLog

router = APIRouter(prefix="/api/company", tags=["Company"])


class CompanyUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=150)


@router.get("/profile")
def profile(db: Session = Depends(get_db), auth=Depends(require_auth)):
    tenant = db.query(Tenant).filter(Tenant.id == auth[1].tenant_id).first()
    if not tenant:
        raise HTTPException(404, "Company not found")
    return {
        "id": tenant.id,
        "name": tenant.name,
        "slug": tenant.slug,
        "is_active": tenant.is_active,
        "billing_model": "fixed_monthly_company_fee",
        "features": "all",
    }


@router.patch("/profile", dependencies=[Depends(require_permission("settings.write"))])
def update_profile(data: CompanyUpdate, db: Session = Depends(get_db), auth=Depends(require_auth)):
    tenant = db.query(Tenant).filter(Tenant.id == auth[1].tenant_id).first()
    if not tenant:
        raise HTTPException(404, "Company not found")
    old_name = tenant.name
    tenant.name = data.name.strip()
    db.add(AuditLog(tenant_id=tenant.id, user_id=auth[0].id, action="update", entity_type="tenant", entity_id=tenant.id, details=f"Company name changed from '{old_name}' to '{tenant.name}'"))
    db.flush()
    return {"id": tenant.id, "name": tenant.name, "slug": tenant.slug}
