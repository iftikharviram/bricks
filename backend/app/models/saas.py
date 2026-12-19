from __future__ import annotations
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from app.core.time import utcnow

class SaaSPlan(Base):
    __tablename__ = 'saas_plans'
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str | None] = mapped_column(String(300))
    # One fixed monthly company fee. Feature/usage limits are intentionally not used.
    monthly_price: Mapped[Decimal] = mapped_column(Numeric(12,2), nullable=False, default=0)
    # Legacy fields retained for backward-compatible migrations; never enforced.
    max_users: Mapped[int] = mapped_column(Integer, nullable=False, default=1000000)
    max_employees: Mapped[int] = mapped_column(Integer, nullable=False, default=1000000)
    max_production_records_month: Mapped[int] = mapped_column(Integer, nullable=False, default=1000000000)
    max_storage_mb: Mapped[int] = mapped_column(Integer, nullable=False, default=100000000)
    trial_days: Mapped[int] = mapped_column(Integer, nullable=False, default=14)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    features_json: Mapped[str] = mapped_column(String(4000), nullable=False, default='[]')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

class Subscription(Base):
    __tablename__ = 'subscriptions'
    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey('tenants.id', ondelete='CASCADE'), nullable=False, index=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey('saas_plans.id', ondelete='RESTRICT'), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default='trial')
    started_on: Mapped[date] = mapped_column(Date, nullable=False)
    trial_ends_on: Mapped[date | None] = mapped_column(Date)
    current_period_start: Mapped[date] = mapped_column(Date, nullable=False)
    current_period_end: Mapped[date] = mapped_column(Date, nullable=False)
    monthly_fee: Mapped[Decimal] = mapped_column(Numeric(12,2), nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default='PKR')
    auto_renew: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    next_billing_date: Mapped[date | None] = mapped_column(Date)
    canceled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    __table_args__ = (UniqueConstraint('tenant_id', name='uq_subscription_tenant'),)

class UsageCounter(Base):
    __tablename__ = 'usage_counters'
    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey('tenants.id', ondelete='CASCADE'), nullable=False, index=True)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    metric: Mapped[str] = mapped_column(String(50), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    __table_args__ = (UniqueConstraint('tenant_id','period_start','metric',name='uq_usage_tenant_period_metric'),)
