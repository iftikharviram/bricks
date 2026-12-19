from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.models.party import Party
from app.core.database import get_db
from app.models.payment import PartyPayment
from app.services.party_payment_service import record_party_payment

router = APIRouter(prefix="/api/party-payments", tags=["Party Payments"])

class PartyPaymentCreate(BaseModel):
    party_id: int
    payment_type: str
    amount: Decimal
    payment_date: date
    payment_method: str = "cash"
    description: str | None = None
    cash_account_code: str = "1100"

@router.post("/")
def create_payment(data: PartyPaymentCreate, db: Session = Depends(get_db)):
    return record_party_payment(db, **data.model_dump())

@router.get("/")
def list_payments(party_id: int | None = None, payment_type: str | None = None, db: Session = Depends(get_db)):
    q = db.query(PartyPayment)
    if party_id is not None:
        q = q.filter(PartyPayment.party_id == party_id)
    if payment_type:
        q = q.filter(PartyPayment.payment_type == payment_type)
    return q.order_by(PartyPayment.payment_date.desc(), PartyPayment.id.desc()).all()
