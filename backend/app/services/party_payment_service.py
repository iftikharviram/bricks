from __future__ import annotations

from datetime import date
from decimal import Decimal
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.accounting import Account, JournalEntry, JournalEntryLine
from app.models.payment import PartyPayment, PartyPaymentType
from app.models.party import Party
from app.services.accounting_service import create_journal_entry
from app.services.financial_year_guard import ensure_date_postable

ACCOUNT_BY_TYPE = {
    PartyPaymentType.CUSTOMER_RECEIPT.value: "1400",
    PartyPaymentType.SUPPLIER_PAYMENT.value: "2200",
    PartyPaymentType.JAMADAAR_PAYMENT.value: "2300",
    PartyPaymentType.EMPLOYEE_SALARY.value: "2400",
}


def _account(db: Session, code: str) -> Account:
    account = db.scalar(select(Account).where(Account.code == code, Account.is_active.is_(True)))
    if not account:
        raise ValueError(f"Required account {code} does not exist.")
    return account


def record_party_payment(
    db: Session, *, party_id: int, payment_type: str, amount: Decimal,
    payment_date: date, payment_method: str, description: str | None = None,
    cash_account_code: str = "1100",
) -> PartyPayment:
    if amount <= 0:
        raise ValueError("Payment amount must be greater than zero.")
    ensure_date_postable(db, payment_date)
    if payment_type not in ACCOUNT_BY_TYPE:
        raise ValueError(f"Unsupported payment type: {payment_type}.")
    target = _account(db, ACCOUNT_BY_TYPE[payment_type])
    cash = _account(db, cash_account_code)

    party = db.get(Party, party_id)
    if not party:
        raise ValueError(f"Party {party_id} not found.")

    debit, credit = db.execute(select(
        func.coalesce(func.sum(JournalEntryLine.debit), 0),
        func.coalesce(func.sum(JournalEntryLine.credit), 0),
    ).join(JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id).where(
        JournalEntryLine.account_id == target.id,
        JournalEntryLine.party_id == party_id,
        JournalEntry.is_posted.is_(True),
    )).one()
    debit = Decimal(str(debit or 0))
    credit = Decimal(str(credit or 0))
    outstanding = debit - credit if payment_type == PartyPaymentType.CUSTOMER_RECEIPT.value else credit - debit
    if outstanding < amount:
        raise ValueError(f"Payment exceeds outstanding balance. Outstanding: {outstanding}.")

    payment = PartyPayment(
        party_id=party_id, payment_type=payment_type, amount=amount,
        payment_date=payment_date, payment_method=payment_method,
        cash_account_id=cash.id, description=description,
    )
    db.add(payment)
    db.flush()

    if payment_type == PartyPaymentType.CUSTOMER_RECEIPT.value:
        lines = [
            {"account_id": cash.id, "debit": amount, "credit": Decimal("0"), "party_id": None},
            {"account_id": target.id, "debit": Decimal("0"), "credit": amount, "party_id": party_id},
        ]
    else:
        lines = [
            {"account_id": target.id, "debit": amount, "credit": Decimal("0"), "party_id": party_id},
            {"account_id": cash.id, "debit": Decimal("0"), "credit": amount, "party_id": None},
        ]

    create_journal_entry(
        db, entry_date=payment_date,
        description=description or payment_type.replace("_", " ").title(),
        reference_type="party_payment", reference_id=payment.id, lines=lines,
    )
    return payment
