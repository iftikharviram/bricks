from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.time import utcnow
from app.models.accounting import (
    JournalEntry,
    JournalEntryLine,
)
from app.services.account_service import get_system_account
from app.services.financial_year_guard import ensure_date_postable


def generate_entry_number(
    db: Session,
    entry_date: date,
) -> str:
    """Return a concurrency-safe journal number.

    JournalEntry.id is allocated by the database primary-key sequence, so it
    is safe even when multiple users create entries at the same time.  The
    date remains human-friendly while the globally unique id prevents the
    old ``SELECT last + 1`` race condition.

    The function is called before the entry exists, therefore it returns a
    placeholder.  ``create_journal_entry`` replaces it with the final number
    after ``flush()`` assigns the primary key.
    """
    return f"JV-PENDING-{uuid4().hex}"


def create_journal_entry(
    db: Session,
    *,
    entry_date: date,
    description: str,
    lines: list[dict],
    reference_type: str | None = None,
    reference_id: int | None = None,
    auto_post: bool = True,
) -> JournalEntry:

    ensure_date_postable(db, entry_date)

    if not lines:
        raise ValueError(
            "Journal entry must contain at least one line."
        )

    total_debit = Decimal("0.00")
    total_credit = Decimal("0.00")

    for line in lines:

        debit = Decimal(
            str(line.get("debit", "0"))
        )

        credit = Decimal(
            str(line.get("credit", "0"))
        )

        if debit < 0 or credit < 0:
            raise ValueError(
                "Debit and credit cannot be negative."
            )

        if debit > 0 and credit > 0:
            raise ValueError(
                "A journal line cannot contain "
                "both debit and credit."
            )

        if debit == 0 and credit == 0:
            raise ValueError(
                "A journal line must contain "
                "a debit or credit amount."
            )

        total_debit += debit
        total_credit += credit

    if total_debit != total_credit:
        raise ValueError(
            f"Unbalanced journal entry: "
            f"Debit={total_debit}, "
            f"Credit={total_credit}"
        )

    entry_number = generate_entry_number(
        db,
        entry_date,
    )

    entry = JournalEntry(
        entry_number=entry_number,
        entry_date=entry_date,
        description=description,
        reference_type=reference_type,
        reference_id=reference_id,
        is_posted=False,
    )

    db.add(entry)
    db.flush()

    # The database has now assigned the immutable primary key.  Building the
    # visible voucher number from that key is safe under concurrent requests.
    entry.entry_number = (
        f"JV-{entry_date.strftime('%Y%m%d')}-{entry.id:06d}"
    )
    db.flush()

    for line in lines:

        journal_line = JournalEntryLine(
            journal_entry_id=entry.id,
            account_id=line["account_id"],
            party_id=line.get("party_id"),
            description=line.get("description"),
            debit=Decimal(
                str(line.get("debit", "0"))
            ),
            credit=Decimal(
                str(line.get("credit", "0"))
            ),
        )

        db.add(journal_line)

    db.flush()

    if auto_post:
        post_journal_entry(
            db,
            entry,
        )

    return entry


def post_journal_entry(
    db: Session,
    entry: JournalEntry,
) -> JournalEntry:

    if entry.is_posted:
        raise ValueError(
            "Journal entry is already posted."
        )

    entry.is_posted = True
    entry.posted_at = utcnow()

    db.flush()

    return entry


# ── Labour Accounting Functions ──────────────────────


def create_labour_advance_entry(
    db: Session,
    *,
    labourer_id: int,
    party_id: int,
    amount: Decimal,
    advance_date: date,
    description: str,
    advance_id: int,
) -> JournalEntry:

    if amount <= 0:
        raise ValueError(
            "Labour advance must be greater than zero."
        )

    labour_advance_account = get_system_account(
        db,
        "1500",
    )

    cash_account = get_system_account(
        db,
        "1100",
    )

    return create_journal_entry(
        db,
        entry_date=advance_date,
        description=description,
        reference_type="labour_advance",
        reference_id=advance_id,
        lines=[
            {
                "account_id": labour_advance_account.id,
                "party_id": party_id,
                "description": description,
                "debit": amount,
                "credit": Decimal("0.00"),
            },
            {
                "account_id": cash_account.id,
                "party_id": None,
                "description": description,
                "debit": Decimal("0.00"),
                "credit": amount,
            },
        ],
    )


def create_labour_earning_entry(
    db: Session,
    *,
    labourer_id: int,
    party_id: int,
    labour_type: str,
    amount: Decimal,
    entry_date: date,
    circle_id: int,
) -> JournalEntry:

    if amount <= 0:
        raise ValueError(
            "Labour earning must be greater than zero."
        )

    expense_account_codes = {
        "thapaire": "5100",
        "bharai": "5200",
        "jalai": "5300",
        "nakasi": "5400",
    }

    account_code = expense_account_codes.get(
        labour_type
    )

    if not account_code:
        raise ValueError(
            f"Unsupported labour type: {labour_type}"
        )

    expense_account = get_system_account(
        db,
        account_code,
    )

    payable_account = get_system_account(
        db,
        "2100",
    )

    return create_journal_entry(
        db,
        entry_date=entry_date,
        description=(
            f"{labour_type.title()} earning "
            f"for production circle {circle_id}"
        ),
        reference_type="production_circle",
        reference_id=circle_id,
        lines=[
            {
                "account_id": expense_account.id,
                "party_id": None,
                "debit": amount,
                "credit": Decimal("0.00"),
            },
            {
                "account_id": payable_account.id,
                "party_id": party_id,
                "debit": Decimal("0.00"),
                "credit": amount,
            },
        ],
    )


def create_labour_adjustment_entry(
    db: Session,
    *,
    party_id: int,
    amount: Decimal,
    adjustment_date: date,
    adjustment_id: int,
    description: str,
) -> JournalEntry:

    if amount <= 0:
        raise ValueError(
            "Adjustment must be greater than zero."
        )

    payable_account = get_system_account(
        db,
        "2100",
    )

    advance_account = get_system_account(
        db,
        "1500",
    )

    return create_journal_entry(
        db,
        entry_date=adjustment_date,
        description=description,
        reference_type="labour_adjustment",
        reference_id=adjustment_id,
        lines=[
            {
                "account_id": payable_account.id,
                "party_id": party_id,
                "debit": amount,
                "credit": Decimal("0.00"),
            },
            {
                "account_id": advance_account.id,
                "party_id": party_id,
                "debit": Decimal("0.00"),
                "credit": amount,
            },
        ],
    )


def create_labour_payment_entry(
    db: Session,
    *,
    party_id: int,
    amount: Decimal,
    payment_date: date,
    payment_id: int,
    description: str,
) -> JournalEntry:

    if amount <= 0:
        raise ValueError(
            "Payment must be greater than zero."
        )

    payable_account = get_system_account(
        db,
        "2100",
    )

    cash_account = get_system_account(
        db,
        "1100",
    )

    return create_journal_entry(
        db,
        entry_date=payment_date,
        description=description,
        reference_type="labour_payment",
        reference_id=payment_id,
        lines=[
            {
                "account_id": payable_account.id,
                "party_id": party_id,
                "debit": amount,
                "credit": Decimal("0.00"),
            },
            {
                "account_id": cash_account.id,
                "party_id": None,
                "debit": Decimal("0.00"),
                "credit": amount,
            },
        ],
    )


def create_jamadaar_commission_entry(
    db: Session,
    *,
    jamadaar_party_id: int,
    amount: Decimal,
    entry_date: date,
    commission_id: int,
    circle_id: int,
) -> JournalEntry:

    if amount <= 0:
        raise ValueError(
            "Jamadaar commission must be greater than zero."
        )

    commission_account = get_system_account(
        db,
        "5500",
    )

    payable_account = get_system_account(
        db,
        "2300",
    )

    return create_journal_entry(
        db,
        entry_date=entry_date,
        description=(
            f"Jamadaar commission for "
            f"production circle {circle_id}"
        ),
        reference_type="jamadaar_commission",
        reference_id=commission_id,
        lines=[
            {
                "account_id": commission_account.id,
                "party_id": None,
                "debit": amount,
                "credit": Decimal("0.00"),
            },
            {
                "account_id": payable_account.id,
                "party_id": jamadaar_party_id,
                "debit": Decimal("0.00"),
                "credit": amount,
            },
        ],
    )


# ── Reversal Entry ───────────────────────────────────


def reverse_journal_entry(
    db: Session,
    *,
    entry_id: int,
    reversal_date: date,
    reason: str,
) -> JournalEntry:
    original = db.get(JournalEntry, entry_id)
    if not original:
        raise ValueError(
            f"Journal entry {entry_id} not found."
        )

    if not original.is_posted:
        raise ValueError(
            "Cannot reverse an unposted journal entry."
        )

    if original.is_reversed:
        raise ValueError(
            f"Journal entry {original.entry_number} "
            f"is already reversed."
        )

    reversal_lines = []
    for line in original.lines:
        reversal_lines.append({
            "account_id": line.account_id,
            "party_id": line.party_id,
            "description": (
                f"Reversal of {original.entry_number}: "
                f"{line.description or ''}"
            ),
            "debit": line.credit,
            "credit": line.debit,
        })

    reversal_entry = create_journal_entry(
        db,
        entry_date=reversal_date,
        description=(
            f"Reversal of {original.entry_number}: "
            f"{reason}"
        ),
        reference_type="reversal",
        reference_id=original.id,
        lines=reversal_lines,
        auto_post=True,
    )

    original.is_reversed = True
    original.reversal_entry_id = reversal_entry.id
    reversal_entry.reversed_by_entry_id = original.id

    db.flush()

    return reversal_entry


# ── Annual Hisab Kitab ───────────────────────────────


def generate_annual_hisab_kitab(
    db: Session,
    *,
    party_id: int,
    year: int,
) -> dict:
    from app.models.party import Party
    from sqlalchemy import select, func

    party = db.get(Party, party_id)
    if not party:
        raise ValueError(f"Party {party_id} not found.")

    start_date = date(year, 1, 1)
    end_date = date(year, 12, 31)

    stmt = (
        db.query(JournalEntry, JournalEntryLine)
        .join(
            JournalEntryLine,
            JournalEntry.id == JournalEntryLine.journal_entry_id,
        )
        .filter(
            JournalEntry.is_posted.is_(True),
            JournalEntry.entry_date >= start_date,
            JournalEntry.entry_date <= end_date,
            JournalEntryLine.party_id == party_id,
        )
    )

    rows = stmt.order_by(JournalEntry.entry_date).all()

    total_naam = Decimal("0")
    total_jama = Decimal("0")
    entries = []

    for je, jel in rows:
        if jel.debit > 0:
            total_naam += jel.debit
            entries.append({
                "date": je.entry_date,
                "entry_number": je.entry_number,
                "description": je.description,
                "reference_type": je.reference_type,
                "naam": jel.debit,
                "jama": Decimal("0"),
            })
        elif jel.credit > 0:
            total_jama += jel.credit
            entries.append({
                "date": je.entry_date,
                "entry_number": je.entry_number,
                "description": je.description,
                "reference_type": je.reference_type,
                "naam": Decimal("0"),
                "jama": jel.credit,
            })

    opening_balance = _get_closing_balance_before(
        db, party_id, start_date
    )

    closing_balance = opening_balance + total_naam - total_jama

    summary_by_type = {}
    for je, jel in rows:
        ref = je.reference_type or "other"
        if ref not in summary_by_type:
            summary_by_type[ref] = {
                "type": ref,
                "total_naam": Decimal("0"),
                "total_jama": Decimal("0"),
                "count": 0,
            }
        if jel.debit > 0:
            summary_by_type[ref]["total_naam"] += jel.debit
        if jel.credit > 0:
            summary_by_type[ref]["total_jama"] += jel.credit
        summary_by_type[ref]["count"] += 1

    return {
        "party_id": party_id,
        "party_name": party.name,
        "year": year,
        "opening_balance": opening_balance,
        "total_naam": total_naam,
        "total_jama": total_jama,
        "closing_balance": closing_balance,
        "entry_count": len(entries),
        "summary_by_type": list(summary_by_type.values()),
        "entries": entries,
    }


def _get_closing_balance_before(
    db: Session,
    party_id: int,
    before_date: date,
) -> Decimal:
    stmt = (
        db.query(JournalEntry, JournalEntryLine)
        .join(
            JournalEntryLine,
            JournalEntry.id == JournalEntryLine.journal_entry_id,
        )
        .filter(
            JournalEntry.is_posted.is_(True),
            JournalEntry.entry_date < before_date,
            JournalEntryLine.party_id == party_id,
        )
    )

    rows = stmt.all()

    balance = Decimal("0")
    for je, jel in rows:
        if jel.debit > 0:
            balance += jel.debit
        elif jel.credit > 0:
            balance -= jel.credit

    return balance
