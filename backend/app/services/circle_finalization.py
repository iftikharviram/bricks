from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.time import utcnow
from app.models.labour import (
    JamadaarCommission,
    LabourGroup,
    LabourGroupMembership,
    Labourer,
)
from app.models.production import (
    LabourSettlement,
    LabourSettlementStatus,
    ProductionCircle,
    ProductionCircleStatus,
    ProductionRecord,
)
from app.services.accounting_service import create_labour_earning_entry
from app.services.commission_service import (
    calculate_group_thapaire_earning,
    calculate_jamadaar_commission,
)
from app.services.settlement_service import create_labour_settlement


def finalize_production_circle(
    db: Session,
    *,
    circle_id: int,
    settlement_date: date,
) -> dict:
    """Finalize one production circle as one database transaction.

    Advances and adjustments are already accounting transactions when entered.
    Therefore this function only posts the circle's production earnings and
    creates the settlement/commission snapshots. It must never post an
    adjustment a second time.
    """
    circle = db.scalar(
        select(ProductionCircle)
        .where(ProductionCircle.id == circle_id)
        .with_for_update()
    )
    if not circle:
        raise ValueError(f"Circle {circle_id} not found.")

    if circle.status != ProductionCircleStatus.OPEN.value:
        raise ValueError(f"Circle {circle.circle_number} is not open.")

    if settlement_date < circle.start_date:
        raise ValueError("Settlement date cannot be before circle start date.")

    if db.scalar(
        select(LabourSettlement.id).where(
            LabourSettlement.production_circle_id == circle_id,
        ).limit(1)
    ):
        raise ValueError("This circle already has settlement records.")

    # The circle's end date is set before commission-rate lookup and settlement
    # calculations so the finalization date is the authoritative circle date.
    circle.end_date = settlement_date
    db.flush()

    labourer_ids = list(db.scalars(
        select(ProductionRecord.labourer_id)
        .where(ProductionRecord.production_circle_id == circle_id)
        .distinct()
    ).all())

    settlements_created: list[LabourSettlement] = []

    for labourer_id in labourer_ids:
        labourer = db.get(Labourer, labourer_id)
        if not labourer:
            raise ValueError(f"Labourer {labourer_id} not found.")

        # Post this circle's earning before taking the settlement snapshot.
        # The settlement then derives its net position from the authoritative
        # accounting Khata, including prior balances, advances, adjustments,
        # payments and this circle's earning.
        from app.services.settlement_service import calculate_labour_gross_earning
        gross_earning = calculate_labour_gross_earning(db, circle_id, labourer_id)
        if gross_earning > 0:
            create_labour_earning_entry(
                db,
                labourer_id=labourer_id,
                party_id=labourer.party_id,
                labour_type=labourer.labour_type,
                amount=gross_earning,
                entry_date=settlement_date,
                circle_id=circle_id,
            )

        settlement = create_labour_settlement(
            db,
            circle_id=circle_id,
            labourer_id=labourer_id,
        )

        settlement.status = LabourSettlementStatus.FINALIZED.value
        settlement.settlement_date = settlement_date
        settlement.finalized_at = utcnow()
        db.flush()
        settlements_created.append(settlement)

    # Commission is calculated only from Thapaire earnings and only for
    # members who belonged to the group during this circle.
    group_ids = list(db.scalars(
        select(LabourGroup.id)
        .join(LabourGroupMembership, LabourGroupMembership.group_id == LabourGroup.id)
        .join(ProductionRecord, ProductionRecord.labourer_id == LabourGroupMembership.labourer_id)
        .where(
            ProductionRecord.production_circle_id == circle_id,
            ProductionRecord.stage == "thapaire",
            LabourGroupMembership.start_date <= ProductionRecord.production_date,
            (
                LabourGroupMembership.end_date.is_(None)
                | (LabourGroupMembership.end_date >= ProductionRecord.production_date)
            ),
        )
        .distinct()
    ).all())

    commissions_created: list[JamadaarCommission] = []
    for group_id in group_ids:
        group_earning = calculate_group_thapaire_earning(db, group_id, circle_id)
        if group_earning <= 0:
            continue

        commission = calculate_jamadaar_commission(
            db,
            circle_id=circle_id,
            group_id=group_id,
        )
        if commission.commission_amount > 0:
            from app.services.accounting_service import create_jamadaar_commission_entry
            create_jamadaar_commission_entry(
                db,
                jamadaar_party_id=commission.jamadaar_party_id,
                amount=commission.commission_amount,
                entry_date=settlement_date,
                commission_id=commission.id,
                circle_id=circle_id,
            )
            commissions_created.append(commission)

    circle.status = ProductionCircleStatus.COMPLETED.value
    circle.completed_at = utcnow()
    db.flush()

    return {
        "circle_id": circle.id,
        "circle_number": circle.circle_number,
        "settlements": len(settlements_created),
        "commissions": len(commissions_created),
        "status": "finalized",
    }
