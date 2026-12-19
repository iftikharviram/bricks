from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.auth import require_auth
from app.core.database import get_db
from app.models.employee import Employee
from app.models.expense import Expense
from app.models.inventory import InventoryItem
from app.models.labour import Labourer
from app.models.party import Party
from app.models.production import ProductionCircle
from app.models.sales import Sale
from app.models.tenant import Tenant

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary")
def dashboard_summary(db: Session = Depends(get_db), auth=Depends(require_auth)):
    tenant_id = auth[1].tenant_id
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()

    # Tenant-scoped ORM queries are protected by the PostgreSQL RLS policy in production;
    # explicit filters are kept here as defense-in-depth and for SQLite test compatibility.
    parties = db.query(func.count(Party.id)).filter(Party.tenant_id == tenant_id, Party.is_active.is_(True)).scalar() or 0
    labourers = db.query(func.count(Labourer.id)).filter(Labourer.tenant_id == tenant_id, Labourer.is_active.is_(True)).scalar() or 0
    employees = db.query(func.count(Employee.id)).filter(Employee.tenant_id == tenant_id, Employee.is_active.is_(True)).scalar() or 0
    inventory_items = db.query(func.count(InventoryItem.id)).filter(InventoryItem.tenant_id == tenant_id, InventoryItem.is_active.is_(True)).scalar() or 0
    open_circles = db.query(func.count(ProductionCircle.id)).filter(ProductionCircle.tenant_id == tenant_id, ProductionCircle.status == "open").scalar() or 0

    sales_today = db.query(func.coalesce(func.sum(Sale.total_amount), 0)).filter(
        Sale.tenant_id == tenant_id, Sale.sale_date == date.today()
    ).scalar() or Decimal("0")
    expenses_today = db.query(func.coalesce(func.sum(Expense.amount), 0)).filter(
        Expense.tenant_id == tenant_id, Expense.expense_date == date.today()
    ).scalar() or Decimal("0")

    return {
        "company": {"id": tenant.id, "name": tenant.name, "slug": tenant.slug} if tenant else None,
        "counts": {
            "parties": parties,
            "labourers": labourers,
            "employees": employees,
            "inventory_items": inventory_items,
            "open_production_circles": open_circles,
        },
        "today": {
            "sales": str(sales_today),
            "expenses": str(expenses_today),
            "net_cash_activity": str(Decimal(sales_today) - Decimal(expenses_today)),
        },
        "features": "all",
        "billing_model": "fixed_monthly_company_fee",
    }
