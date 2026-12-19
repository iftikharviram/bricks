from __future__ import annotations
from app.models.tenant import TenantScopedMixin

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    DateTime,
    CheckConstraint,
    ForeignKey,
    Numeric,
    UniqueConstraint,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.core.database import Base


class InventoryItem(TenantScopedMixin, Base):
    __tablename__ = "inventory_items"
    __table_args__ = (
        UniqueConstraint("tenant_id", "name", name="uq_inventory_tenant_name"),
        CheckConstraint("current_stock >= 0", name="ck_inventory_current_stock_nonnegative"),
        CheckConstraint("average_cost >= 0", name="ck_inventory_average_cost_nonnegative"),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
                nullable=False,
    )

    item_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    unit: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    current_stock: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    average_cost: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        default=True,
        nullable=False,
    )


class StockMovement(TenantScopedMixin, Base):
    __tablename__ = "stock_movements"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_stock_movement_quantity_positive"),
        CheckConstraint("unit_cost >= 0", name="ck_stock_movement_unit_cost_nonnegative"),
        CheckConstraint("total_cost >= 0", name="ck_stock_movement_total_cost_nonnegative"),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    inventory_item_id: Mapped[int] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    movement_date: Mapped[date] = mapped_column(
        nullable=False,
        index=True,
    )

    movement_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        nullable=False,
    )

    unit_cost: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    total_cost: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    reference_type: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    reference_id: Mapped[int | None] = mapped_column(
        nullable=True,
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

    inventory_item: Mapped["InventoryItem"] = relationship()
