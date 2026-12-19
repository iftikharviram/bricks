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
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.core.database import Base


class LabourType(str, Enum):
    THAPAIRE = "thapaire"
    BHARAI = "bharai"
    JALAI = "jalai"
    NAKASI = "nakasi"


class LabourPaymentMethod(str, Enum):
    PER_EINT = "per_eint"
    MONTHLY_SALARY = "monthly_salary"


class LabourRateUnit(str, Enum):
    PER_1000_EINTS = "per_1000_eints"
    MONTHLY = "monthly"


class Labourer(TenantScopedMixin, Base):
    __tablename__ = "labourers"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    party_id: Mapped[int] = mapped_column(
        ForeignKey("parties.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )

    labour_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )

    payment_method: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    joining_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    party: Mapped["Party"] = relationship(
        back_populates="labourer"
    )

    rates: Mapped[list["LabourRate"]] = relationship(
        back_populates="labourer",
        cascade="all, delete-orphan",
    )

    group_memberships: Mapped[list["LabourGroupMembership"]] = relationship(
        back_populates="labourer",
    )

    advances: Mapped[list["LabourAdvance"]] = relationship(
        back_populates="labourer",
        cascade="all, delete-orphan",
    )

    adjustments: Mapped[list["LabourAdjustment"]] = relationship(
        back_populates="labourer",
        cascade="all, delete-orphan",
    )


class LabourRate(TenantScopedMixin, Base):
    __tablename__ = "labour_rates"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    labourer_id: Mapped[int] = mapped_column(
        ForeignKey("labourers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    rate: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )

    unit: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    effective_from: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    effective_to: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    labourer: Mapped["Labourer"] = relationship(
        back_populates="rates"
    )


class LabourGroup(TenantScopedMixin, Base):
    __tablename__ = "labour_groups"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    jamadaar_id: Mapped[int] = mapped_column(
        ForeignKey("parties.id", ondelete="RESTRICT"),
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

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    memberships: Mapped[list["LabourGroupMembership"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )

    commission_rates: Mapped[list["JamadaarCommissionRate"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )


class LabourGroupMembership(TenantScopedMixin, Base):
    __tablename__ = "labour_group_memberships"

    __table_args__ = (
        UniqueConstraint(
            "group_id",
            "labourer_id",
            "start_date",
            name="uq_group_labourer_start",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    group_id: Mapped[int] = mapped_column(
        ForeignKey("labour_groups.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    labourer_id: Mapped[int] = mapped_column(
        ForeignKey("labourers.id", ondelete="RESTRICT"),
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

    group: Mapped["LabourGroup"] = relationship(
        back_populates="memberships"
    )

    labourer: Mapped["Labourer"] = relationship(
        back_populates="group_memberships"
    )


class JamadaarCommissionRate(TenantScopedMixin, Base):
    __tablename__ = "jamadaar_commission_rates"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    group_id: Mapped[int] = mapped_column(
        ForeignKey("labour_groups.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    rate: Mapped[Decimal] = mapped_column(
        Numeric(7, 4),
        nullable=False,
    )

    effective_from: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    effective_to: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    group: Mapped["LabourGroup"] = relationship(
        back_populates="commission_rates"
    )


class LabourAdvance(TenantScopedMixin, Base):
    __tablename__ = "labour_advances"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    labourer_id: Mapped[int] = mapped_column(
        ForeignKey(
            "labourers.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    advance_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    labourer: Mapped["Labourer"] = relationship(
        back_populates="advances"
    )


class LabourAdjustment(TenantScopedMixin, Base):
    __tablename__ = "labour_adjustments"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    labourer_id: Mapped[int] = mapped_column(
        ForeignKey(
            "labourers.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    adjustment_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    labourer: Mapped["Labourer"] = relationship(
        back_populates="adjustments"
    )


class JamadaarCommission(TenantScopedMixin, Base):
    __tablename__ = "jamadaar_commissions"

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

    group_id: Mapped[int] = mapped_column(
        ForeignKey(
            "labour_groups.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    jamadaar_party_id: Mapped[int] = mapped_column(
        ForeignKey(
            "parties.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )

    total_group_earning: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        nullable=False,
    )

    commission_rate: Mapped[Decimal] = mapped_column(
        Numeric(7, 4),
        nullable=False,
    )

    commission_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utcnow,
        nullable=False,
    )


class LabourPayment(TenantScopedMixin, Base):
    __tablename__ = "labour_payments"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    labourer_id: Mapped[int] = mapped_column(
        ForeignKey(
            "labourers.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    party_id: Mapped[int] = mapped_column(
        ForeignKey(
            "parties.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    settlement_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "labour_settlements.id",
            ondelete="RESTRICT",
        ),
        nullable=True,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2),
        nullable=False,
    )

    payment_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )

    payment_method: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utcnow,
        nullable=False,
    )
