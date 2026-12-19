from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.production import (
    LabourSettlement,
    ProductionCircle,
    ProductionRecord,
)
from app.schemas import (
    LabourSettlementResponse,
    ProductionCircleCreate,
    ProductionCircleResponse,
    ProductionRecordCreate,
    ProductionRecordResponse,
)
from app.services.production_service import (
    create_production_circle,
    create_production_record,
)

router = APIRouter(prefix="/api/production", tags=["Production"])


# ── Production Circles ───────────────────────────────


@router.post("/circles", response_model=ProductionCircleResponse)
def create_circle(data: ProductionCircleCreate, db: Session = Depends(get_db)):
    circle = create_production_circle(
        db,
        circle_number=data.circle_number,
        start_date=data.start_date,
        notes=data.notes,
    )
    return circle


@router.get("/circles", response_model=list[ProductionCircleResponse])
def list_circles(
    status: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = db.query(ProductionCircle)
    if status:
        stmt = stmt.filter(ProductionCircle.status == status)
    return stmt.order_by(ProductionCircle.id.desc()).all()


@router.get("/circles/{circle_id}", response_model=ProductionCircleResponse)
def get_circle(circle_id: int, db: Session = Depends(get_db)):
    circle = db.get(ProductionCircle, circle_id)
    if not circle:
        raise ValueError(f"Circle {circle_id} not found.")
    return circle


@router.post("/circles/{circle_id}/close")
def close_circle(circle_id: int, settlement_date: date, db: Session = Depends(get_db)):
    from app.services.circle_finalization import finalize_production_circle

    circle = db.get(ProductionCircle, circle_id)
    if not circle:
        raise ValueError(f"Circle {circle_id} not found.")

    if circle.status != "open":
        raise ValueError("Circle is not open.")

    result = finalize_production_circle(
        db,
        circle_id=circle_id,
        settlement_date=settlement_date,
    )

    return {"message": f"Circle {circle.circle_number} finalized.", **result}


# ── Production Records ───────────────────────────────


@router.post("/circles/{circle_id}/records", response_model=ProductionRecordResponse)
def create_record(
    circle_id: int,
    data: ProductionRecordCreate,
    db: Session = Depends(get_db),
):
    record = create_production_record(
        db,
        circle_id=circle_id,
        labourer_id=data.labourer_id,
        production_date=data.production_date,
        quantity=data.quantity,
        stage=data.stage,
        notes=data.notes,
    )
    return record


@router.get("/circles/{circle_id}/records", response_model=list[ProductionRecordResponse])
def list_circle_records(
    circle_id: int,
    db: Session = Depends(get_db),
):
    return (
        db.query(ProductionRecord)
        .filter(ProductionRecord.production_circle_id == circle_id)
        .order_by(ProductionRecord.production_date)
        .all()
    )


# ── Settlements ──────────────────────────────────────


@router.get(
    "/circles/{circle_id}/settlements",
    response_model=list[LabourSettlementResponse],
)
def list_circle_settlements(
    circle_id: int,
    db: Session = Depends(get_db),
):
    return (
        db.query(LabourSettlement)
        .filter(LabourSettlement.production_circle_id == circle_id)
        .all()
    )
