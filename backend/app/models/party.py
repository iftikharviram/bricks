from __future__ import annotations
from app.models.tenant import TenantScopedMixin

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Party(TenantScopedMixin, Base):
    __tablename__ = "parties"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        index=True,
    )

    phone: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    address: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    roles: Mapped[list["PartyRole"]] = relationship(
        back_populates="party",
        cascade="all, delete-orphan",
    )

    labourer: Mapped["Labourer | None"] = relationship(
        back_populates="party",
        uselist=False,
    )

    employee: Mapped["Employee | None"] = relationship(
        back_populates="party",
        uselist=False,
    )


class PartyRole(TenantScopedMixin, Base):
    __tablename__ = "party_roles"

    __table_args__ = (
        UniqueConstraint(
            "party_id",
            "role",
            name="uq_party_role",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    party_id: Mapped[int] = mapped_column(
        ForeignKey("parties.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    role: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    party: Mapped["Party"] = relationship(
        back_populates="roles"
    )
