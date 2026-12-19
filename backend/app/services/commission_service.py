from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.labour import (
    JamadaarCommission,
    JamadaarCommissionRate,
    LabourGroup,
    LabourGroupMembership,
)
from app.models.production import ProductionCircle, ProductionRecord, ProductionStage


def get_applicable_commission_rate(
    db: Session,
    group_id: int,
    effective_date: date,
) -> JamadaarCommissionRate:
    stmt = (
        select(JamadaarCommissionRate)
        .where(
            JamadaarCommissionRate.group_id == group_id,
            JamadaarCommissionRate.effective_from <= effective_date,
            (
                (JamadaarCommissionRate.effective_to.is_(None))
                | (JamadaarCommissionRate.effective_to >= effective_date)
            ),
        )
        .order_by(JamadaarCommissionRate.effective_from.desc())
    )
    rate = db.scalar(stmt)
    if not rate:
        raise ValueError(
            f"No commission rate found for group {group_id} on {effective_date}."
        )
    return rate


def calculate_group_thapaire_earning(
    db: Session,
    group_id: int,
    circle_id: int,
) -> Decimal:
    circle = db.get(ProductionCircle, circle_id)
    if not circle:
        raise ValueError(f"Production circle {circle_id} not found.")

    # Membership is evaluated for the production date, not according to the
    # member's status today. This preserves historical group commission.
    stmt = (
        select(func.coalesce(func.sum(ProductionRecord.amount), 0))
        .join(
            LabourGroupMembership,
            LabourGroupMembership.labourer_id == ProductionRecord.labourer_id,
        )
        .where(
            ProductionRecord.production_circle_id == circle_id,
            ProductionRecord.stage == ProductionStage.THAPAIRE.value,
            LabourGroupMembership.group_id == group_id,
            LabourGroupMembership.start_date <= ProductionRecord.production_date,
            (
                LabourGroupMembership.end_date.is_(None)
                | (LabourGroupMembership.end_date >= ProductionRecord.production_date)
            ),
        )
    )
    return Decimal(str(db.scalar(stmt) or 0)).quantize(Decimal("0.01"))


def calculate_jamadaar_commission(
    db: Session,
    circle_id: int,
    group_id: int,
) -> JamadaarCommission:
    group = db.get(LabourGroup, group_id)
    if not group:
        raise ValueError(f"Labour group {group_id} not found.")

    circle = db.get(ProductionCircle, circle_id)
    if not circle:
        raise ValueError(f"Production circle {circle_id} not found.")

    existing = db.scalar(
        select(JamadaarCommission).where(
            JamadaarCommission.production_circle_id == circle_id,
            JamadaarCommission.group_id == group_id,
        )
    )
    if existing:
        raise ValueError(
            f"Jamadaar commission already exists for group {group_id} in circle {circle_id}."
        )

    total_earning = calculate_group_thapaire_earning(db, group_id, circle_id)
    if total_earning <= 0:
        raise ValueError("Group has no Thapaire earning in this circle.")

    effective_date = circle.end_date or circle.start_date
    commission_rate_record = get_applicable_commission_rate(
        db, group_id, effective_date
    )

    commission_amount = (
        total_earning * commission_rate_record.rate / Decimal("100")
    ).quantize(Decimal("0.01"))

    commission = JamadaarCommission(
        production_circle_id=circle_id,
        group_id=group_id,
        jamadaar_party_id=group.jamadaar_id,
        total_group_earning=total_earning,
        commission_rate=commission_rate_record.rate,
        commission_amount=commission_amount,
    )
    db.add(commission)
    db.flush()
    return commission
