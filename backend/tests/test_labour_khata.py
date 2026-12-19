from datetime import date
from decimal import Decimal

import pytest

from app.models.accounting import JournalEntry, JournalEntryLine
from app.models.labour import LabourAdvance, LabourAdjustment
from app.services.account_service import get_system_account
from app.services.labour_ledger_service import (
    get_labour_advance_balance,
    get_labour_khata,
    get_labour_net_payable,
    get_labour_payable_balance,
)
from app.services.labour_service import record_labour_adjustment, record_labour_advance, record_labour_payment


def test_labour_khata_uses_accounting_ledger(db_session, labourer, party):
    record_labour_advance(
        db_session,
        labourer_id=labourer.id,
        party_id=party.id,
        amount=Decimal("20000"),
        advance_date=date(2026, 8, 1),
        description="Advance",
    )

    payable = get_system_account(db_session, "2100")
    expense = get_system_account(db_session, "5100")
    entry = JournalEntry(
        entry_number="KHATA-TEST-001",
        entry_date=date(2026, 8, 10),
        description="Kachi Eint earning",
        is_posted=True,
    )
    db_session.add(entry)
    db_session.flush()
    db_session.add_all([
        JournalEntryLine(
            journal_entry_id=entry.id,
            account_id=expense.id,
            debit=Decimal("90000"),
            credit=Decimal("0"),
        ),
        JournalEntryLine(
            journal_entry_id=entry.id,
            account_id=payable.id,
            party_id=party.id,
            debit=Decimal("0"),
            credit=Decimal("90000"),
        ),
    ])
    db_session.flush()

    assert get_labour_advance_balance(db_session, labourer_id=labourer.id, as_of=date(2026, 8, 10)) == Decimal("20000.00")
    assert get_labour_payable_balance(db_session, labourer_id=labourer.id, as_of=date(2026, 8, 10)) == Decimal("90000.00")
    assert get_labour_net_payable(db_session, labourer_id=labourer.id, as_of=date(2026, 8, 10)) == Decimal("70000.00")

    khata = get_labour_khata(
        db_session,
        labourer_id=labourer.id,
        start_date=date(2026, 8, 1),
        end_date=date(2026, 8, 10),
    )
    assert khata["total_naam"] == Decimal("20000.00")
    assert khata["total_jama"] == Decimal("90000.00")
    assert khata["closing_balance"] == Decimal("-70000.00")
    assert khata["balance_side"] == "company_owes_labourer"


def test_adjustment_cannot_exceed_outstanding_advance(db_session, labourer, party):
    record_labour_advance(
        db_session,
        labourer_id=labourer.id,
        party_id=party.id,
        amount=Decimal("10000"),
        advance_date=date(2026, 8, 1),
    )

    with pytest.raises(ValueError, match="exceeds available advance"):
        record_labour_adjustment(
            db_session,
            labourer_id=labourer.id,
            party_id=party.id,
            amount=Decimal("10001"),
            adjustment_date=date(2026, 8, 2),
        )


def test_adjustment_reduces_advance_and_not_duplicate_at_finalization(db_session, labourer, party):
    record_labour_advance(
        db_session,
        labourer_id=labourer.id,
        party_id=party.id,
        amount=Decimal("20000"),
        advance_date=date(2026, 8, 1),
    )
    adjustment = record_labour_adjustment(
        db_session,
        labourer_id=labourer.id,
        party_id=party.id,
        amount=Decimal("15000"),
        adjustment_date=date(2026, 8, 2),
    )
    assert adjustment.id is not None
    assert get_labour_advance_balance(db_session, labourer_id=labourer.id, as_of=date(2026, 8, 2)) == Decimal("5000.00")
    assert get_labour_net_payable(db_session, labourer_id=labourer.id, as_of=date(2026, 8, 2)) == Decimal("-5000.00")


def test_payment_is_limited_to_net_payable(db_session, labourer, party):
    record_labour_advance(
        db_session,
        labourer_id=labourer.id,
        party_id=party.id,
        amount=Decimal("20000"),
        advance_date=date(2026, 8, 1),
    )
    payable = get_system_account(db_session, "2100")
    expense = get_system_account(db_session, "5100")
    entry = JournalEntry(
        entry_number="PAY-TEST-001",
        entry_date=date(2026, 8, 10),
        description="Earning",
        is_posted=True,
    )
    db_session.add(entry)
    db_session.flush()
    db_session.add_all([
        JournalEntryLine(journal_entry_id=entry.id, account_id=expense.id, debit=Decimal("90000"), credit=Decimal("0")),
        JournalEntryLine(journal_entry_id=entry.id, account_id=payable.id, party_id=party.id, debit=Decimal("0"), credit=Decimal("90000")),
    ])
    db_session.flush()

    with pytest.raises(ValueError, match="exceeds net payable"):
        record_labour_payment(
            db_session,
            labourer_id=labourer.id,
            party_id=party.id,
            settlement_id=None,
            amount=Decimal("70001"),
            payment_date=date(2026, 8, 10),
            payment_method="cash",
        )
