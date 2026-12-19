from __future__ import annotations
from app.models.tenant import TenantScopedMixin

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.core.database import Base


class Customer(TenantScopedMixin, Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    party_id: Mapped[int] = mapped_column(
        ForeignKey("parties.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )

    credit_limit: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    party: Mapped["Party"] = relationship()


class Supplier(TenantScopedMixin, Base):
    __tablename__ = "suppliers"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    party_id: Mapped[int] = mapped_column(
        ForeignKey("parties.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )

    company_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    party: Mapped["Party"] = relationship()


class Sale(TenantScopedMixin, Base):
    __tablename__ = "sales"
    __table_args__ = (
        CheckConstraint("total_amount > 0", name="ck_sale_total_positive"),
        CheckConstraint("paid_amount >= 0", name="ck_sale_paid_nonnegative"),
        CheckConstraint("paid_amount <= total_amount", name="ck_sale_paid_lte_total"),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    sale_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )

    sale_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        nullable=False,
    )

    paid_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utcnow,
        nullable=False,
    )

    customer: Mapped["Customer"] = relationship()

    items: Mapped[list["SaleItem"]] = relationship(
        back_populates="sale",
        cascade="all, delete-orphan",
    )


class SaleItem(TenantScopedMixin, Base):
    __tablename__ = "sale_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_sale_item_quantity_positive"),
        CheckConstraint("rate >= 0", name="ck_sale_item_rate_nonnegative"),
        CheckConstraint("amount > 0", name="ck_sale_item_amount_positive"),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    sale_id: Mapped[int] = mapped_column(
        ForeignKey("sales.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    brick_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    inventory_item_id: Mapped[int | None] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        nullable=False,
    )

    rate: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        nullable=False,
    )

    sale: Mapped["Sale"] = relationship(back_populates="items")
    inventory_item: Mapped["InventoryItem | None"] = relationship()


class Purchase(TenantScopedMixin, Base):
    __tablename__ = "purchases"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_purchase_quantity_positive"),
        CheckConstraint("rate >= 0", name="ck_purchase_rate_nonnegative"),
        CheckConstraint("total_amount > 0", name="ck_purchase_total_positive"),
        CheckConstraint("paid_amount >= 0", name="ck_purchase_paid_nonnegative"),
        CheckConstraint("paid_amount <= total_amount", name="ck_purchase_paid_lte_total"),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    supplier_id: Mapped[int] = mapped_column(
        ForeignKey("suppliers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    inventory_item_id: Mapped[int | None] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    purchase_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )

    item_description: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        nullable=False,
    )

    rate: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )

    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        nullable=False,
    )

    paid_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utcnow,
        nullable=False,
    )

    supplier: Mapped["Supplier"] = relationship()
    inventory_item: Mapped["InventoryItem | None"] = relationship()
