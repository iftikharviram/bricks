from __future__ import annotations
from app.models.tenant import TenantScopedMixin

from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    UniqueConstraint,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.core.database import Base


class FinancialYearStatus(str, Enum):
    OPEN = "open"
    CLOSED = "closed"


class FinancialYear(TenantScopedMixin, Base):
    __tablename__ = "financial_years"
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="uq_financial_year_tenant_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    end_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(20), default=FinancialYearStatus.OPEN.value, nullable=False, index=True
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    closing: Mapped["AnnualClosing | None"] = relationship(
        back_populates="financial_year",
        uselist=False,
        cascade="all, delete-orphan",
    )


class AnnualClosing(TenantScopedMixin, Base):
    __tablename__ = "annual_closings"

    id: Mapped[int] = mapped_column(primary_key=True)
    financial_year_id: Mapped[int] = mapped_column(
        ForeignKey("financial_years.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
        index=True,
    )
    total_revenue: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)
    total_expenses: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)
    net_profit: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)
    cash_balance: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    financial_year: Mapped["FinancialYear"] = relationship(back_populates="closing")
    balances: Mapped[list["AnnualClosingBalance"]] = relationship(
        back_populates="closing",
        cascade="all, delete-orphan",
    )


class AnnualClosingBalance(TenantScopedMixin, Base):
    __tablename__ = "annual_closing_balances"

    __table_args__ = (
        UniqueConstraint(
            "annual_closing_id",
            "account_id",
            "party_id",
            name="uq_annual_closing_account_party",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    annual_closing_id: Mapped[int] = mapped_column(
        ForeignKey("annual_closings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    account_id: Mapped[int] = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    party_id: Mapped[int | None] = mapped_column(
        ForeignKey("parties.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    debit_total: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)
    credit_total: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)
    balance: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)

    closing: Mapped["AnnualClosing"] = relationship(back_populates="balances")
    account: Mapped["Account"] = relationship()
    party: Mapped["Party | None"] = relationship()
