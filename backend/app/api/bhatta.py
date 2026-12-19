from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.bhatta import BhattaBatch
from app.services.bhatta_service import complete_bhatta_batch, list_available_manufacturing_costs
from pydantic import BaseModel

router = APIRouter(prefix="/api/bhatta", tags=["Bhatta Conversion"])

class BhattaBatchCreate(BaseModel):
    batch_number: str
    batch_date: date
    input_item_id: int
    input_quantity: Decimal
    output_item_id: int
    output_quantity: Decimal
    production_circle_id: int | None = None
    cost_journal_entry_ids: list[int] = []
    notes: str | None = None

@router.post("/batches")
def create_batch(data: BhattaBatchCreate, db: Session = Depends(get_db)):
    return complete_bhatta_batch(db, **data.model_dump())

@router.get("/available-costs")
def available_costs(
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
):
    return list_available_manufacturing_costs(db, start_date, end_date)


@router.get("/batches")
def list_batches(db: Session = Depends(get_db)):
    return db.query(BhattaBatch).order_by(BhattaBatch.batch_date.desc(), BhattaBatch.id.desc()).all()

@router.get("/batches/{batch_id}")
def get_batch(batch_id: int, db: Session = Depends(get_db)):
    batch = db.get(BhattaBatch, batch_id)
    if not batch:
        raise ValueError(f"Bhatta batch {batch_id} not found.")
    return batch
