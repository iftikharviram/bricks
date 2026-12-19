from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.labour import LabourAdjustment, LabourAdvance, LabourPayment
from app.models.production import (
    LabourSettlement,
    LabourSettlementStatus,
    ProductionCircle,
    ProductionRecord,
)
from app.services.labour_ledger_service import (
    get_labour_ledger_balance_before,
)


def _money(value) -> Decimal:
    return Decimal(str(value or 0)).quantize(Decimal("0.01"))


def calculate_labour_gross_earning(
    db: Session,
    circle_id: int,
    labourer_id: int,
) -> Decimal:
    stmt = select(
        func.coalesce(func.sum(ProductionRecord.amount), 0)
    ).where(
        ProductionRecord.production_circle_id == circle_id,
        ProductionRecord.labourer_id == labourer_id,
    )
    return _money(db.scalar(stmt))


def calculate_labour_advances(
    db: Session,
    labourer_id: int,
    circle_start: date,
    circle_end: date | None,
) -> Decimal:
    stmt = select(func.coalesce(func.sum(LabourAdvance.amount), 0)).where(
        LabourAdvance.labourer_id == labourer_id,
        LabourAdvance.advance_date >= circle_start,
    )
    if circle_end is not None:
        stmt = stmt.where(LabourAdvance.advance_date <= circle_end)
    return _money(db.scalar(stmt))


def calculate_labour_adjustments(
    db: Session,
    labourer_id: int,
    circle_start: date,
    circle_end: date | None,
) -> Decimal:
    stmt = select(func.coalesce(func.sum(LabourAdjustment.amount), 0)).where(
        LabourAdjustment.labourer_id == labourer_id,
        LabourAdjustment.adjustment_date >= circle_start,
    )
    if circle_end is not None:
        stmt = stmt.where(LabourAdjustment.adjustment_date <= circle_end)
    return _money(db.scalar(stmt))


def get_previous_settlement(
    db: Session,
    labourer_id: int,
    current_circle_id: int,
) -> LabourSettlement | None:
    stmt = (
        select(LabourSettlement)
        .where(
            LabourSettlement.labourer_id == labourer_id,
            LabourSettlement.production_circle_id != current_circle_id,
            LabourSettlement.status.in_([
                LabourSettlementStatus.FINALIZED.value,
                LabourSettlementStatus.PAID.value,
            ]),
        )
        .order_by(LabourSettlement.id.desc())
        .limit(1)
    )
    return db.scalar(stmt)


def create_labour_settlement(
    db: Session,
    circle_id: int,
    labourer_id: int,
    commission_amount: Decimal = Decimal("0.00"),
) -> LabourSettlement:
    """Create a settlement snapshot without duplicating accounting entries.

    The authoritative balance comes from the labourer's accounting Khata.
    Advances and adjustments recorded during the circle are already posted to
    accounting, so finalization must not post them a second time.
    """
    circle = db.get(ProductionCircle, circle_id)
    if not circle:
        raise ValueError(f"Production circle {circle_id} not found.")

    existing = db.execute(
        select(LabourSettlement).where(
            LabourSettlement.production_circle_id == circle_id,
            LabourSettlement.labourer_id == labourer_id,
        )
    ).scalar_one_or_none()
    if existing:
        raise ValueError(
            f"Settlement already exists for labourer {labourer_id} in circle {circle_id}."
        )

    settlement_date = circle.end_date or circle.start_date
    opening_balance = get_labour_ledger_balance_before(
        db,
        labourer_id=labourer_id,
        before_date=circle.start_date,
    )

    gross_earning = calculate_labour_gross_earning(db, circle_id, labourer_id)
    advance_amount = calculate_labour_advances(
        db, labourer_id, circle.start_date, circle.end_date
    )
    adjustment_amount = calculate_labour_adjustments(
        db, labourer_id, circle.start_date, circle.end_date
    )
    payment_stmt = select(func.coalesce(func.sum(LabourPayment.amount), 0)).where(
        LabourPayment.labourer_id == labourer_id,
        LabourPayment.payment_date >= circle.start_date,
    )
    if circle.end_date is not None:
        payment_stmt = payment_stmt.where(LabourPayment.payment_date <= circle.end_date)
    payment_amount = _money(db.scalar(payment_stmt))

    # The ledger is authoritative. This avoids reconstructing the balance from
    # selected source tables and prevents double-counting old payments or
    # adjustments. Positive ledger balance means the labourer owes the company;
    # therefore a negative ledger balance is a payable to the labourer.
    from app.services.labour_ledger_service import get_labour_ledger_balance
    closing_ledger_balance = get_labour_ledger_balance(
        db, labourer_id=labourer_id, as_of=settlement_date
    )
    net_amount = _money(-closing_ledger_balance)

    settlement = LabourSettlement(
        production_circle_id=circle_id,
        labourer_id=labourer_id,
        gross_earning=gross_earning,
        advance_amount=advance_amount,
        adjustment_amount=adjustment_amount,
        commission_amount=Decimal("0.00"),
        payment_amount=payment_amount,
        opening_balance=opening_balance,
        net_amount=net_amount,
        closing_balance=-net_amount,
        status=LabourSettlementStatus.DRAFT.value,
        settlement_date=settlement_date,
    )
    db.add(settlement)
    db.flush()
    return settlement
