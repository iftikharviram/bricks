from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.production import LabourSettlement, LabourSettlementStatus
from app.schemas import LabourSettlementResponse
from app.services.circle_finalization import finalize_production_circle
from app.services.labour_service import record_labour_payment

router = APIRouter(prefix="/api/settlements", tags=["Settlements"])


@router.post("/circles/{circle_id}/finalize")
def finalize_circle(
    circle_id: int,
    settlement_date: date,
    db: Session = Depends(get_db),
):
    return finalize_production_circle(
        db,
        circle_id=circle_id,
        settlement_date=settlement_date,
    )


@router.get("/", response_model=list[LabourSettlementResponse])
def list_settlements(
    labourer_id: int | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = db.query(LabourSettlement)
    if labourer_id:
        stmt = stmt.filter(LabourSettlement.labourer_id == labourer_id)
    if status:
        stmt = stmt.filter(LabourSettlement.status == status)
    return stmt.order_by(LabourSettlement.id.desc()).all()


@router.get("/{settlement_id}", response_model=LabourSettlementResponse)
def get_settlement(settlement_id: int, db: Session = Depends(get_db)):
    settlement = db.get(LabourSettlement, settlement_id)
    if not settlement:
        raise ValueError(f"Settlement {settlement_id} not found.")
    return settlement


class SettlementPaymentCreate(BaseModel):
    amount: Decimal
    payment_date: date
    payment_method: str
    description: str | None = None


@router.post("/{settlement_id}/pay", response_model=LabourSettlementResponse)
def pay_settlement(
    settlement_id: int,
    data: SettlementPaymentCreate,
    db: Session = Depends(get_db),
):
    settlement = db.get(LabourSettlement, settlement_id)
    if not settlement:
        raise ValueError(f"Settlement {settlement_id} not found.")

    if settlement.status == LabourSettlementStatus.DRAFT.value:
        raise ValueError("Settlement must be finalized before payment.")
    if settlement.status == LabourSettlementStatus.PAID.value:
        raise ValueError("Settlement is already fully paid.")

    labourer = settlement.labourer
    record_labour_payment(
        db,
        labourer_id=labourer.id,
        party_id=labourer.party_id,
        settlement_id=settlement.id,
        amount=data.amount,
        payment_date=data.payment_date,
        payment_method=data.payment_method,
        description=data.description,
    )
    db.refresh(settlement)
    return settlement
