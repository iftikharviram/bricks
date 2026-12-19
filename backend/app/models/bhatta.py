from __future__ import annotations
from app.models.tenant import TenantScopedMixin

from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.core.database import Base


class BhattaBatchStatus(str, Enum):
    OPEN = "open"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class BhattaBatch(TenantScopedMixin, Base):
    __tablename__ = "bhatta_batches"
    __table_args__ = (
        UniqueConstraint("tenant_id", "batch_number", name="uq_bhatta_batch_tenant_number"),
        UniqueConstraint("tenant_id", "production_circle_id", name="uq_bhatta_batch_tenant_circle"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    batch_number: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    batch_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    input_item_id: Mapped[int] = mapped_column(ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False)
    production_circle_id: Mapped[int | None] = mapped_column(ForeignKey("production_circles.id", ondelete="RESTRICT"), nullable=True, index=True)
    input_quantity: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)
    output_item_id: Mapped[int] = mapped_column(ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False)
    output_quantity: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)
    wastage_quantity: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False, default=Decimal("0.00"))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=BhattaBatchStatus.COMPLETED.value, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    input_cost: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False, default=Decimal("0.00"))
    manufacturing_cost: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False, default=Decimal("0.00"))
    total_cost: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False, default=Decimal("0.00"))
    output_unit_cost: Mapped[Decimal] = mapped_column(Numeric(16, 4), nullable=False, default=Decimal("0.0000"))

    production_circle = relationship("ProductionCircle", foreign_keys=[production_circle_id])

    input_item = relationship("InventoryItem", foreign_keys=[input_item_id])
    output_item = relationship("InventoryItem", foreign_keys=[output_item_id])


class BhattaBatchCostAllocation(TenantScopedMixin, Base):
    __tablename__ = "bhatta_batch_cost_allocations"
    __table_args__ = (UniqueConstraint("tenant_id", "journal_entry_id", name="uq_bhatta_cost_alloc_tenant_journal"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    bhatta_batch_id: Mapped[int] = mapped_column(ForeignKey("bhatta_batches.id", ondelete="CASCADE"), nullable=False, index=True)
    journal_entry_id: Mapped[int] = mapped_column(ForeignKey("journal_entries.id", ondelete="RESTRICT"), nullable=False, index=True)
    allocated_amount: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)
    cost_category: Mapped[str] = mapped_column(String(50), nullable=False)

    batch = relationship("BhattaBatch", back_populates="cost_allocations")
    journal_entry = relationship("JournalEntry")

BhattaBatch.cost_allocations = relationship(
    "BhattaBatchCostAllocation",
    back_populates="batch",
    cascade="all, delete-orphan",
)
