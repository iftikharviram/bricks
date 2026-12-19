from __future__ import annotations
from app.models.tenant import TenantScopedMixin

from datetime import date
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ExpenseCategory(TenantScopedMixin, Base):
    __tablename__ = "expense_categories"
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="uq_expense_category_tenant_name"),)

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
                nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    expense_account_id: Mapped[int] = mapped_column(
        ForeignKey(
            "accounts.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        default=True,
        nullable=False,
    )

    expense_account: Mapped["Account"] = relationship()

    expenses: Mapped[list["Expense"]] = relationship(
        back_populates="category",
    )


class Expense(TenantScopedMixin, Base):
    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    expense_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )

    category_id: Mapped[int] = mapped_column(
        ForeignKey(
            "expense_categories.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    party_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "parties.id",
            ondelete="RESTRICT",
        ),
        nullable=True,
        index=True,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        nullable=False,
    )

    payment_method: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    category: Mapped["ExpenseCategory"] = relationship(
        back_populates="expenses",
    )
