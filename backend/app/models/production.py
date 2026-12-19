from __future__ import annotations
from app.models.tenant import TenantScopedMixin

from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    UniqueConstraint,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.core.database import Base


class ProductionCircleStatus(str, Enum):
    OPEN = "open"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ProductionStage(str, Enum):
    THAPAIRE = "thapaire"
    BHARAI = "bharai"
    NAKASI = "nakasi"


class ProductionCircle(TenantScopedMixin, Base):
    __tablename__ = "production_circles"
    __table_args__ = (UniqueConstraint("tenant_id", "circle_number", name="uq_circle_tenant_number"),)

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    circle_number: Mapped[str] = mapped_column(
        String(50),
                nullable=False,
        index=True,
    )

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    end_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default=ProductionCircleStatus.OPEN.value,
        nullable=False,
        index=True,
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

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    production_records: Mapped[list["ProductionRecord"]] = relationship(
        back_populates="circle",
        cascade="all, delete-orphan",
    )

    settlements: Mapped[list["LabourSettlement"]] = relationship(
        back_populates="circle",
        cascade="all, delete-orphan",
    )


class ProductionRecord(TenantScopedMixin, Base):
    __tablename__ = "production_records"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    production_circle_id: Mapped[int] = mapped_column(
        ForeignKey(
            "production_circles.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    labourer_id: Mapped[int] = mapped_column(
        ForeignKey(
            "labourers.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    stage: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )

    production_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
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

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utcnow,
        nullable=False,
    )

    circle: Mapped["ProductionCircle"] = relationship(
        back_populates="production_records"
    )

    labourer: Mapped["Labourer"] = relationship()


class LabourSettlementStatus(str, Enum):
    DRAFT = "draft"
    FINALIZED = "finalized"
    PAID = "paid"


class LabourSettlement(TenantScopedMixin, Base):
    __tablename__ = "labour_settlements"

    __table_args__ = (
        UniqueConstraint(
            "production_circle_id",
            "labourer_id",
            name="uq_circle_labourer_settlement",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    production_circle_id: Mapped[int] = mapped_column(
        ForeignKey(
            "production_circles.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    labourer_id: Mapped[int] = mapped_column(
        ForeignKey(
            "labourers.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    opening_balance: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    gross_earning: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    advance_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    adjustment_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    commission_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    payment_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    net_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    closing_balance: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        default=Decimal("0.00"),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default=LabourSettlementStatus.DRAFT.value,
        nullable=False,
        index=True,
    )

    settlement_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    finalized_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    circle: Mapped["ProductionCircle"] = relationship(
        back_populates="settlements"
    )

    labourer: Mapped["Labourer"] = relationship()
