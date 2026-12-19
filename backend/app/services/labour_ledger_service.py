from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.accounting import JournalEntry, JournalEntryLine
from app.models.labour import Labourer
from app.models.party import Party

LABOUR_ADVANCE_ACCOUNT = "1500"
LABOUR_PAYABLE_ACCOUNT = "2100"


def _decimal(value) -> Decimal:
    return Decimal(str(value or 0)).quantize(Decimal("0.01"))


def get_labour_party_id(db: Session, labourer_id: int) -> int:
    labourer = db.get(Labourer, labourer_id)
    if not labourer:
        raise ValueError(f"Labourer {labourer_id} not found.")
    if not labourer.party_id:
        raise ValueError(f"Labourer {labourer_id} has no party linked.")
    if not db.get(Party, labourer.party_id):
        raise ValueError(f"Party {labourer.party_id} for labourer {labourer_id} not found.")
    return labourer.party_id


def _ledger_rows(
    db: Session,
    *,
    party_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
):
    stmt = (
        select(JournalEntry, JournalEntryLine)
        .join(JournalEntryLine, JournalEntry.id == JournalEntryLine.journal_entry_id)
        .where(
            JournalEntryLine.party_id == party_id,
            JournalEntry.is_posted.is_(True),
        )
    )
    if start_date is not None:
        stmt = stmt.where(JournalEntry.entry_date >= start_date)
    if end_date is not None:
        stmt = stmt.where(JournalEntry.entry_date <= end_date)
    return db.execute(
        stmt.order_by(JournalEntry.entry_date, JournalEntry.id, JournalEntryLine.id)
    ).all()


def get_labour_ledger_balance_before(
    db: Session,
    *,
    labourer_id: int,
    before_date: date,
) -> Decimal:
    """Return the signed Khata balance strictly before before_date."""
    party_id = get_labour_party_id(db, labourer_id)
    rows = _ledger_rows(db, party_id=party_id, end_date=None)
    balance = Decimal("0.00")
    for journal, line in rows:
        if journal.entry_date >= before_date:
            continue
        balance += _decimal(line.debit) - _decimal(line.credit)
    return balance


def get_labour_ledger_balance(
    db: Session,
    *,
    labourer_id: int,
    as_of: date | None = None,
) -> Decimal:
    """Return the signed labour Khata balance.

    Positive = Naam / labourer owes the company.
    Negative = Jama / company owes the labourer.
    """
    party_id = get_labour_party_id(db, labourer_id)
    rows = _ledger_rows(db, party_id=party_id, end_date=as_of)
    balance = Decimal("0.00")
    for _, line in rows:
        balance += _decimal(line.debit) - _decimal(line.credit)
    return balance


def get_labour_advance_balance(
    db: Session,
    *,
    labourer_id: int,
    as_of: date | None = None,
) -> Decimal:
    """Outstanding advance asset for a labourer, independent of wage payable."""
    from app.services.account_service import get_system_account

    party_id = get_labour_party_id(db, labourer_id)
    account = get_system_account(db, LABOUR_ADVANCE_ACCOUNT)
    _, _, balance = _party_account_balance(
        db, account.id, party_id, as_of
    )
    return balance


def get_labour_payable_balance(
    db: Session,
    *,
    labourer_id: int,
    as_of: date | None = None,
) -> Decimal:
    """Outstanding wages payable to a labourer. Positive means company owes."""
    from app.services.account_service import get_system_account

    party_id = get_labour_party_id(db, labourer_id)
    account = get_system_account(db, LABOUR_PAYABLE_ACCOUNT)
    _, _, debit_minus_credit = _party_account_balance(
        db, account.id, party_id, as_of
    )
    return -debit_minus_credit


def _party_account_balance(
    db: Session,
    account_id: int,
    party_id: int,
    as_of: date | None,
) -> tuple[Decimal, Decimal, Decimal]:
    stmt = select(
        func.coalesce(func.sum(JournalEntryLine.debit), 0),
        func.coalesce(func.sum(JournalEntryLine.credit), 0),
    ).join(
        JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id
    ).where(
        JournalEntryLine.account_id == account_id,
        JournalEntryLine.party_id == party_id,
        JournalEntry.is_posted.is_(True),
    )
    if as_of is not None:
        stmt = stmt.where(JournalEntry.entry_date <= as_of)
    debit, credit = db.execute(stmt).one()
    debit = _decimal(debit)
    credit = _decimal(credit)
    return debit, credit, debit - credit


def get_labour_khata(
    db: Session,
    *,
    labourer_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    labourer = db.get(Labourer, labourer_id)
    if not labourer:
        raise ValueError(f"Labourer {labourer_id} not found.")

    party_id = get_labour_party_id(db, labourer_id)
    rows = _ledger_rows(
        db,
        party_id=party_id,
        start_date=start_date,
        end_date=end_date,
    )

    running = (
        get_labour_ledger_balance_before(
            db, labourer_id=labourer_id, before_date=start_date
        )
        if start_date else Decimal("0.00")
    )
    opening_balance = running

    entries: list[dict] = []
    total_naam = Decimal("0.00")
    total_jama = Decimal("0.00")

    for journal, line in rows:
        naam = _decimal(line.debit)
        jama = _decimal(line.credit)
        total_naam += naam
        total_jama += jama
        running += naam - jama
        entries.append({
            "date": journal.entry_date,
            "entry_number": journal.entry_number,
            "detail": line.description or journal.description,
            "reference_type": journal.reference_type,
            "reference_id": journal.reference_id,
            "naam": naam,
            "jama": jama,
            "baaqi": running,
            "balance_side": (
                "labourer_owes_company" if running > 0
                else "company_owes_labourer" if running < 0
                else "settled"
            ),
        })

    closing = running
    return {
        "labourer_id": labourer_id,
        "party_id": party_id,
        "labourer_name": labourer.party.name,
        "start_date": start_date,
        "end_date": end_date,
        "opening_balance": opening_balance,
        "total_naam": total_naam,
        "total_jama": total_jama,
        "closing_balance": closing,
        "balance_side": (
            "labourer_owes_company" if closing > 0
            else "company_owes_labourer" if closing < 0
            else "settled"
        ),
        "entries": entries,
    }


def get_labour_net_payable(
    db: Session,
    *,
    labourer_id: int,
    as_of: date | None = None,
) -> Decimal:
    """Net amount the company owes the labourer after outstanding advances."""
    payable = get_labour_payable_balance(
        db, labourer_id=labourer_id, as_of=as_of
    )
    advance = get_labour_advance_balance(
        db, labourer_id=labourer_id, as_of=as_of
    )
    # An adjustment can transfer part of an outstanding advance to the
    # payable account before the related earning is posted.  That temporary
    # debit balance is not money owed by the company; it simply represents
    # an advance adjustment waiting for the earning entry.  Never let that
    # negative liability offset the remaining advance twice.
    payable_for_settlement = max(payable, Decimal("0.00"))
    return _decimal(payable_for_settlement - advance)


def get_advance_balance_before(
    db: Session,
    *,
    labourer_id: int,
    before_date: date,
) -> Decimal:
    """Outstanding advance immediately before a given date."""
    if before_date <= date.min:
        return Decimal("0.00")
    return get_labour_advance_balance(
        db,
        labourer_id=labourer_id,
        as_of=before_date,
    )


def validate_adjustment_amount(
    db: Session,
    *,
    labourer_id: int,
    adjustment_date: date,
    amount: Decimal,
) -> None:
    if amount <= 0:
        raise ValueError("Adjustment amount must be greater than zero.")
    available = get_labour_advance_balance(
        db,
        labourer_id=labourer_id,
        as_of=adjustment_date,
    )
    if amount > available:
        raise ValueError(
            f"Adjustment of Rs.{amount} exceeds available advance "
            f"balance of Rs.{available} for labourer {labourer_id}."
        )
