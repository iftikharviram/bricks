from datetime import date

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.labour import (
    LabourAdvance,
    LabourAdjustment,
    LabourGroup,
    LabourGroupMembership,
    LabourRate,
    Labourer,
    LabourPayment,
    JamadaarCommissionRate,
)
from app.schemas import (
    CommissionRateCreate,
    CommissionRateResponse,
    GroupMembershipCreate,
    LabourAdvanceCreate,
    LabourAdvanceResponse,
    LabourAdjustmentCreate,
    LabourAdjustmentResponse,
    LabourGroupCreate,
    LabourGroupResponse,
    LabourPaymentCreate,
    LabourPaymentResponse,
    LabourKhataResponse,
    LabourRateCreate,
    LabourRateResponse,
    LabourerCreate,
    LabourerResponse,
)
from app.services.labour_service import (
    record_labour_advance,
    record_labour_adjustment,
    record_labour_payment,
)
from app.services.labour_ledger_service import (
    get_labour_advance_balance,
    get_labour_khata,
    get_labour_net_payable,
    get_labour_payable_balance,
)

router = APIRouter(prefix="/api/labour", tags=["Labour"])


# ── Labourers ────────────────────────────────────────


@router.post("/labourers", response_model=LabourerResponse)
def create_labourer(data: LabourerCreate, db: Session = Depends(get_db)):
    labourer = Labourer(
        party_id=data.party_id,
        labour_type=data.labour_type,
        payment_method=data.payment_method,
        joining_date=data.joining_date,
    )
    db.add(labourer)
    db.flush()

    return labourer


@router.get("/labourers", response_model=list[LabourerResponse])
def list_labourers(
    labour_type: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = db.query(Labourer)
    if labour_type:
        stmt = stmt.filter(Labourer.labour_type == labour_type)
    return stmt.filter(Labourer.is_active.is_(True)).all()


@router.get("/labourers/{labourer_id}", response_model=LabourerResponse)
def get_labourer(labourer_id: int, db: Session = Depends(get_db)):
    labourer = db.get(Labourer, labourer_id)
    if not labourer:
        raise ValueError(f"Labourer {labourer_id} not found.")
    return labourer


class LabourerUpdate(BaseModel):
    labour_type: str | None = None
    payment_method: str | None = None


@router.put("/labourers/{labourer_id}", response_model=LabourerResponse)
def update_labourer(
    labourer_id: int,
    data: LabourerUpdate,
    db: Session = Depends(get_db),
):
    labourer = db.get(Labourer, labourer_id)
    if not labourer:
        raise ValueError(f"Labourer {labourer_id} not found.")

    if data.labour_type is not None:
        labourer.labour_type = data.labour_type
    if data.payment_method is not None:
        labourer.payment_method = data.payment_method

    db.flush()
    return labourer


@router.delete("/labourers/{labourer_id}")
def deactivate_labourer(labourer_id: int, db: Session = Depends(get_db)):
    labourer = db.get(Labourer, labourer_id)
    if not labourer:
        raise ValueError(f"Labourer {labourer_id} not found.")

    labourer.is_active = False
    db.flush()

    return {"message": f"Labourer {labourer_id} deactivated."}


# ── Labour Khata ─────────────────────────────────────


@router.get("/labourers/{labourer_id}/khata", response_model=LabourKhataResponse)
def get_khata(
    labourer_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
):
    return get_labour_khata(
        db,
        labourer_id=labourer_id,
        start_date=start_date,
        end_date=end_date,
    )


@router.get("/labourers/{labourer_id}/balance")
def get_labour_balance(
    labourer_id: int,
    as_of: date | None = None,
    db: Session = Depends(get_db),
):
    advance = get_labour_advance_balance(db, labourer_id=labourer_id, as_of=as_of)
    payable = get_labour_payable_balance(db, labourer_id=labourer_id, as_of=as_of)
    net_payable = get_labour_net_payable(db, labourer_id=labourer_id, as_of=as_of)
    return {
        "labourer_id": labourer_id,
        "advance_balance": advance,
        "payable_balance": payable,
        "net_payable": net_payable,
        "balance_side": (
            "company_owes_labourer" if net_payable > 0
            else "labourer_owes_company" if net_payable < 0
            else "settled"
        ),
    }


# ── Labour Rates ─────────────────────────────────────


@router.post("/rates", response_model=LabourRateResponse)
def create_labour_rate(data: LabourRateCreate, db: Session = Depends(get_db)):
    rate = LabourRate(
        labourer_id=data.labourer_id,
        rate=data.rate,
        unit=data.unit,
        effective_from=data.effective_from,
        effective_to=data.effective_to,
    )
    db.add(rate)
    db.flush()
    return rate


@router.get("/rates", response_model=list[LabourRateResponse])
def list_labour_rates(
    labourer_id: int | None = None,
    db: Session = Depends(get_db),
):
    stmt = db.query(LabourRate)
    if labourer_id:
        stmt = stmt.filter(LabourRate.labourer_id == labourer_id)
    return stmt.all()


# ── Labour Groups ────────────────────────────────────


@router.post("/groups", response_model=LabourGroupResponse)
def create_labour_group(data: LabourGroupCreate, db: Session = Depends(get_db)):
    group = LabourGroup(
        name=data.name,
        jamadaar_id=data.jamadaar_id,
        start_date=data.start_date,
        end_date=data.end_date,
    )
    db.add(group)
    db.flush()
    return group


@router.get("/groups", response_model=list[LabourGroupResponse])
def list_labour_groups(db: Session = Depends(get_db)):
    return db.query(LabourGroup).filter(
        LabourGroup.is_active.is_(True)
    ).all()


@router.post("/groups/{group_id}/members")
def add_group_member(
    group_id: int,
    data: dict,
    db: Session = Depends(get_db),
):
    from datetime import date

    membership = LabourGroupMembership(
        group_id=group_id,
        labourer_id=data["labourer_id"],
        start_date=data.get("start_date", date.today()),
        end_date=data.get("end_date"),
    )
    db.add(membership)
    db.flush()
    return {"id": membership.id, "message": "Member added"}


# ── Advances ─────────────────────────────────────────


@router.post("/advances", response_model=LabourAdvanceResponse)
def create_advance(data: LabourAdvanceCreate, db: Session = Depends(get_db)):
    advance = record_labour_advance(
        db,
        labourer_id=data.labourer_id,
        party_id=data.party_id,
        amount=data.amount,
        advance_date=data.advance_date,
        description=data.description,
    )
    return advance


@router.get("/advances", response_model=list[LabourAdvanceResponse])
def list_advances(
    labourer_id: int | None = None,
    db: Session = Depends(get_db),
):
    stmt = db.query(LabourAdvance)
    if labourer_id:
        stmt = stmt.filter(LabourAdvance.labourer_id == labourer_id)
    return stmt.order_by(LabourAdvance.advance_date.desc()).all()


# ── Adjustments ──────────────────────────────────────


@router.post("/adjustments", response_model=LabourAdjustmentResponse)
def create_adjustment(
    data: LabourAdjustmentCreate,
    db: Session = Depends(get_db),
):
    return record_labour_adjustment(
        db,
        labourer_id=data.labourer_id,
        party_id=data.party_id,
        amount=data.amount,
        adjustment_date=data.adjustment_date,
        description=data.description,
    )


@router.get("/adjustments", response_model=list[LabourAdjustmentResponse])
def list_adjustments(
    labourer_id: int | None = None,
    db: Session = Depends(get_db),
):
    stmt = db.query(LabourAdjustment)
    if labourer_id:
        stmt = stmt.filter(LabourAdjustment.labourer_id == labourer_id)
    return stmt.order_by(LabourAdjustment.adjustment_date.desc()).all()


# ── Payments ──────────────────────────────────────────


@router.post("/payments", response_model=LabourPaymentResponse)
def create_payment(data: LabourPaymentCreate, db: Session = Depends(get_db)):
    return record_labour_payment(
        db,
        labourer_id=data.labourer_id,
        party_id=data.party_id,
        settlement_id=data.settlement_id,
        amount=data.amount,
        payment_date=data.payment_date,
        payment_method=data.payment_method,
        description=data.description,
    )


@router.get("/payments", response_model=list[LabourPaymentResponse])
def list_payments(
    labourer_id: int | None = None,
    db: Session = Depends(get_db),
):
    stmt = db.query(LabourPayment)
    if labourer_id:
        stmt = stmt.filter(LabourPayment.labourer_id == labourer_id)
    return stmt.order_by(LabourPayment.payment_date.desc()).all()


# ── Commission Rates ──────────────────────────────────


@router.post("/commission-rates", response_model=CommissionRateResponse)
def create_commission_rate(data: CommissionRateCreate, group_id: int, db: Session = Depends(get_db)):
    rate = JamadaarCommissionRate(
        group_id=group_id,
        rate=data.rate,
        effective_from=data.effective_from,
        effective_to=data.effective_to,
    )
    db.add(rate)
    db.flush()
    return rate


@router.get("/commission-rates", response_model=list[CommissionRateResponse])
def list_commission_rates(
    group_id: int | None = None,
    db: Session = Depends(get_db),
):
    stmt = db.query(JamadaarCommissionRate)
    if group_id:
        stmt = stmt.filter(JamadaarCommissionRate.group_id == group_id)
    return stmt.all()


# ── Group Members ─────────────────────────────────────


@router.get("/groups/{group_id}/members")
def list_group_members(group_id: int, db: Session = Depends(get_db)):
    return (
        db.query(LabourGroupMembership)
        .filter(LabourGroupMembership.group_id == group_id)
        .all()
    )
