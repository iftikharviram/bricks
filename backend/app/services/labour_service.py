from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.labour import (
    LabourAdjustment,
    LabourAdvance,
    LabourPayment,
    LabourPaymentMethod,
    LabourRate,
    LabourRateUnit,
    Labourer,
)
from app.services.accounting_service import (
    create_labour_adjustment_entry,
    create_labour_advance_entry,
    create_labour_payment_entry,
)
from app.services.financial_year_guard import ensure_date_postable
from app.services.labour_ledger_service import (
    get_labour_net_payable,
    validate_adjustment_amount,
)


def get_labourer(db: Session, labourer_id: int) -> Labourer:
    labourer = db.get(Labourer, labourer_id)
    if not labourer:
        raise ValueError(f"Labourer {labourer_id} not found.")
    if not labourer.is_active:
        raise ValueError(f"Labourer {labourer_id} is inactive.")
    return labourer


def get_applicable_rate(
    db: Session,
    labourer_id: int,
    effective_date: date,
) -> LabourRate:
    stmt = (
        select(LabourRate)
        .where(
            LabourRate.labourer_id == labourer_id,
            LabourRate.effective_from <= effective_date,
            (
                (LabourRate.effective_to.is_(None))
                | (LabourRate.effective_to >= effective_date)
            ),
        )
        .order_by(LabourRate.effective_from.desc())
    )
    rate = db.scalar(stmt)
    if not rate:
        raise ValueError(
            f"No labour rate found for labourer {labourer_id} on {effective_date}."
        )
    return rate


def calculate_per_eint_earning(quantity: Decimal, rate: Decimal) -> Decimal:
    if quantity <= 0:
        raise ValueError("Production quantity must be greater than zero.")
    if rate < 0:
        raise ValueError("Labour rate cannot be negative.")
    return (quantity / Decimal("1000")) * rate


def validate_labour_payment_method(
    labourer: Labourer,
    expected_method: LabourPaymentMethod,
) -> None:
    if labourer.payment_method != expected_method:
        raise ValueError(
            f"Labourer {labourer.id} has payment method {labourer.payment_method}, "
            f"but {expected_method} is required."
        )


def _validate_party(db: Session, labourer: Labourer, party_id: int) -> None:
    if labourer.party_id != party_id:
        raise ValueError(
            f"Party {party_id} does not belong to labourer {labourer.id}."
        )


def record_labour_advance(
    db: Session,
    *,
    labourer_id: int,
    party_id: int,
    amount: Decimal,
    advance_date: date,
    description: str | None = None,
) -> LabourAdvance:
    if amount <= 0:
        raise ValueError("Advance amount must be greater than zero.")
    ensure_date_postable(db, advance_date)

    labourer = get_labourer(db, labourer_id)
    _validate_party(db, labourer, party_id)

    advance = LabourAdvance(
        labourer_id=labourer.id,
        advance_date=advance_date,
        amount=amount,
        description=description,
    )
    db.add(advance)
    db.flush()

    create_labour_advance_entry(
        db,
        labourer_id=labourer.id,
        party_id=labourer.party_id,
        amount=amount,
        advance_date=advance_date,
        description=description or f"Advance paid to {labourer.party.name}",
        advance_id=advance.id,
    )
    return advance


def record_labour_adjustment(
    db: Session,
    *,
    labourer_id: int,
    party_id: int,
    amount: Decimal,
    adjustment_date: date,
    description: str | None = None,
) -> LabourAdjustment:
    ensure_date_postable(db, adjustment_date)
    labourer = get_labourer(db, labourer_id)
    _validate_party(db, labourer, party_id)
    validate_adjustment_amount(
        db,
        labourer_id=labourer_id,
        adjustment_date=adjustment_date,
        amount=amount,
    )

    adjustment = LabourAdjustment(
        labourer_id=labourer_id,
        adjustment_date=adjustment_date,
        amount=amount,
        description=description,
    )
    db.add(adjustment)
    db.flush()

    create_labour_adjustment_entry(
        db,
        party_id=labourer.party_id,
        amount=amount,
        adjustment_date=adjustment_date,
        adjustment_id=adjustment.id,
        description=description or f"Advance adjustment for {labourer.party.name}",
    )
    return adjustment


def record_labour_payment(
    db: Session,
    *,
    labourer_id: int,
    party_id: int,
    settlement_id: int | None,
    amount: Decimal,
    payment_date: date,
    payment_method: str,
    description: str | None = None,
) -> LabourPayment:
    from app.models.production import LabourSettlement, LabourSettlementStatus

    if amount <= 0:
        raise ValueError("Payment amount must be greater than zero.")
    ensure_date_postable(db, payment_date)

    labourer = get_labourer(db, labourer_id)
    _validate_party(db, labourer, party_id)

    if settlement_id is not None:
        settlement = db.get(LabourSettlement, settlement_id)
        if not settlement:
            raise ValueError(f"Settlement {settlement_id} not found.")
        if settlement.labourer_id != labourer_id:
            raise ValueError("Settlement does not belong to this labourer.")
        if settlement.status == LabourSettlementStatus.DRAFT.value:
            raise ValueError("Settlement must be finalized before payment.")
        if settlement.status == LabourSettlementStatus.PAID.value:
            raise ValueError("Settlement is already fully paid.")

    available = get_labour_net_payable(
        db,
        labourer_id=labourer_id,
        as_of=payment_date,
    )
    if amount > available:
        raise ValueError(
            f"Payment of Rs.{amount} exceeds net payable balance of Rs.{available}."
        )

    payment = LabourPayment(
        labourer_id=labourer_id,
        party_id=labourer.party_id,
        settlement_id=settlement_id,
        amount=amount,
        payment_date=payment_date,
        payment_method=payment_method,
        description=description,
    )
    db.add(payment)
    db.flush()

    create_labour_payment_entry(
        db,
        party_id=labourer.party_id,
        amount=amount,
        payment_date=payment_date,
        payment_id=payment.id,
        description=description or f"Payment to {labourer.party.name}",
    )

    if settlement_id is not None:
        settlement = db.get(LabourSettlement, settlement_id)
        settlement_paid = (settlement.net_amount or Decimal("0"))
        from sqlalchemy import func
        paid = db.scalar(
            select(func.coalesce(func.sum(LabourPayment.amount), 0)).where(
                LabourPayment.settlement_id == settlement_id
            )
        )
        if paid >= settlement_paid:
            settlement.status = LabourSettlementStatus.PAID.value
        else:
            settlement.status = LabourSettlementStatus.FINALIZED.value
        db.flush()

    return payment
