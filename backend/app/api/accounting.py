from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.accounting import Account, JournalEntry, JournalEntryLine
from app.schemas import (
    JournalEntryCreate,
    JournalEntryResponse,
    ReversalCreate,
)
from app.services.accounting_service import (
    create_journal_entry,
    post_journal_entry,
    reverse_journal_entry,
    generate_annual_hisab_kitab,
)

router = APIRouter(prefix="/api/accounting", tags=["Accounting"])


# ── Accounts ─────────────────────────────────────────


@router.get("/accounts")
def list_accounts(db: Session = Depends(get_db)):
    accounts = db.query(Account).filter(
        Account.is_active.is_(True)
    ).order_by(Account.code).all()

    return [
        {
            "id": a.id,
            "code": a.code,
            "name": a.name,
            "account_type": a.account_type,
            "is_system": a.is_system,
        }
        for a in accounts
    ]


# ── Journal Entries ──────────────────────────────────


@router.post("/journal-entries", response_model=JournalEntryResponse)
def create_entry(data: JournalEntryCreate, db: Session = Depends(get_db)):
    entry = create_journal_entry(
        db,
        entry_date=data.entry_date,
        description=data.description,
        lines=[
            {
                "account_id": line.account_id,
                "party_id": line.party_id,
                "description": line.description,
                "debit": line.debit,
                "credit": line.credit,
            }
            for line in data.lines
        ],
        reference_type=data.reference_type,
        reference_id=data.reference_id,
    )
    return entry


@router.get("/journal-entries", response_model=list[JournalEntryResponse])
def list_entries(
    reference_type: str | None = None,
    is_posted: bool | None = None,
    db: Session = Depends(get_db),
):
    stmt = db.query(JournalEntry)
    if reference_type:
        stmt = stmt.filter(JournalEntry.reference_type == reference_type)
    if is_posted is not None:
        stmt = stmt.filter(JournalEntry.is_posted == is_posted)
    return stmt.order_by(JournalEntry.entry_date.desc()).all()


# ── Reports ──────────────────────────────────────────


@router.get("/roznamcha")
def roznamcha(
    from_date: str | None = None,
    to_date: str | None = None,
    db: Session = Depends(get_db),
):
    from datetime import date as date_type

    stmt = (
        db.query(JournalEntry, JournalEntryLine)
        .join(JournalEntryLine, JournalEntry.id == JournalEntryLine.journal_entry_id)
        .filter(JournalEntry.is_posted.is_(True))
    )

    if from_date:
        stmt = stmt.filter(
            JournalEntry.entry_date >= date_type.fromisoformat(from_date)
        )
    if to_date:
        stmt = stmt.filter(
            JournalEntry.entry_date <= date_type.fromisoformat(to_date)
        )

    from decimal import Decimal as _Decimal

    rows = stmt.order_by(JournalEntry.entry_date, JournalEntry.id).all()

    entries = []
    for je, jel in rows:
        entries.append({
            "id": jel.id,
            "entry_date": je.entry_date,
            "entry_number": je.entry_number,
            "description": je.description,
            "debit": str(jel.debit),
            "credit": str(jel.credit),
        })

    total_debit = sum((_Decimal(e["debit"]) for e in entries), _Decimal("0"))
    total_credit = sum((_Decimal(e["credit"]) for e in entries), _Decimal("0"))
    return {
        "entries": entries,
        "total_receipts": str(total_debit),
        "total_payments": str(total_credit),
        "closing_balance": str(total_debit - total_credit),
    }


@router.get("/cash-book")
def cash_book(
    from_date: str | None = None,
    to_date: str | None = None,
    db: Session = Depends(get_db),
):
    from datetime import date as date_type
    from decimal import Decimal
    from sqlalchemy import select
    from app.models.accounting import Account

    cash_account = db.scalar(
        select(Account).where(Account.code == "1100")
    )

    if not cash_account:
        return {"error": "Cash account not found."}

    stmt = (
        db.query(JournalEntry, JournalEntryLine)
        .join(JournalEntryLine, JournalEntry.id == JournalEntryLine.journal_entry_id)
        .filter(
            JournalEntry.is_posted.is_(True),
            JournalEntryLine.account_id == cash_account.id,
        )
    )

    if from_date:
        stmt = stmt.filter(
            JournalEntry.entry_date >= date_type.fromisoformat(from_date)
        )
    if to_date:
        stmt = stmt.filter(
            JournalEntry.entry_date <= date_type.fromisoformat(to_date)
        )

    opening_balance = Decimal("0")
    if from_date:
        opening_rows = (
            db.query(JournalEntryLine)
            .join(JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id)
            .filter(
                JournalEntry.is_posted.is_(True),
                JournalEntryLine.account_id == cash_account.id,
                JournalEntry.entry_date < date_type.fromisoformat(from_date),
            ).all()
        )
        opening_balance = sum((r.debit - r.credit for r in opening_rows), Decimal("0"))

    rows = stmt.order_by(JournalEntry.entry_date).all()

    total_debit = Decimal("0")
    total_credit = Decimal("0")

    entries = []
    for je, jel in rows:
        entries.append({
            "id": jel.id,
            "entry_date": je.entry_date,
            "entry_number": je.entry_number,
            "description": je.description,
            "debit": str(jel.debit),
            "credit": str(jel.credit),
        })
        total_debit += jel.debit
        total_credit += jel.credit

    return {
        "opening_balance": str(opening_balance),
        "total_receipts": str(total_debit),
        "total_payments": str(total_credit),
        "closing_balance": str(opening_balance + total_debit - total_credit),
        "entries": entries,
    }


@router.get("/party-khata/{party_id}")
def party_khata(
    party_id: int,
    db: Session = Depends(get_db),
):
    from decimal import Decimal
    from app.models.party import Party

    party = db.get(Party, party_id)
    if not party:
        return {"error": f"Party {party_id} not found."}

    stmt = (
        db.query(JournalEntry, JournalEntryLine)
        .join(JournalEntryLine, JournalEntry.id == JournalEntryLine.journal_entry_id)
        .filter(
            JournalEntry.is_posted.is_(True),
            JournalEntryLine.party_id == party_id,
        )
    )

    rows = stmt.order_by(JournalEntry.entry_date).all()

    entries = []
    balance = Decimal("0")

    for je, jel in rows:
        if jel.debit > 0:
            balance += jel.debit
            entries.append({
                "date": je.entry_date,
                "description": je.description,
                "naam": str(jel.debit),
                "jama": str(Decimal("0")),
                "baaqi": str(balance),
            })
        elif jel.credit > 0:
            balance -= jel.credit
            entries.append({
                "date": je.entry_date,
                "description": je.description,
                "naam": str(Decimal("0")),
                "jama": str(jel.credit),
                "baaqi": str(balance),
            })

    return {
        "party_id": party.id,
        "party_name": party.name,
        "entries": entries,
        "closing_balance": str(balance),
    }


# ── Reversal Entry ───────────────────────────────────


@router.post("/journal-entries/{entry_id}/reverse", response_model=JournalEntryResponse)
def reverse_entry(
    entry_id: int,
    data: ReversalCreate,
    db: Session = Depends(get_db),
):
    reversal = reverse_journal_entry(
        db,
        entry_id=entry_id,
        reversal_date=data.reversal_date,
        reason=data.reason,
    )
    return reversal


# ── Annual Hisab Kitab ───────────────────────────────


@router.get("/annual-hisab-kitab/{party_id}")
def annual_hisab_kitab(
    party_id: int,
    year: int,
    db: Session = Depends(get_db),
):
    return generate_annual_hisab_kitab(
        db,
        party_id=party_id,
        year=year,
    )
