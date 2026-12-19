from datetime import date
from decimal import Decimal

from app.models.accounting import JournalEntry
from app.services.accounting_service import create_journal_entry


def test_journal_numbers_are_unique_and_monotonic_by_database_id(db_session):
    cash = db_session.query(__import__("app.models.accounting", fromlist=["Account"]).Account).filter_by(code="1100").one()
    capital = db_session.query(__import__("app.models.accounting", fromlist=["Account"]).Account).filter_by(code="3100").one()

    first = create_journal_entry(
        db_session,
        entry_date=date(2026, 9, 2),
        description="Numbering test 1",
        lines=[
            {"account_id": cash.id, "debit": Decimal("100"), "credit": Decimal("0")},
            {"account_id": capital.id, "debit": Decimal("0"), "credit": Decimal("100")},
        ],
    )
    second = create_journal_entry(
        db_session,
        entry_date=date(2026, 9, 2),
        description="Numbering test 2",
        lines=[
            {"account_id": cash.id, "debit": Decimal("200"), "credit": Decimal("0")},
            {"account_id": capital.id, "debit": Decimal("0"), "credit": Decimal("200")},
        ],
    )

    assert first.entry_number != second.entry_number
    assert first.entry_number.endswith(f"{first.id:06d}")
    assert second.entry_number.endswith(f"{second.id:06d}")
    assert db_session.query(JournalEntry.entry_number).count() == db_session.query(JournalEntry.id).count()
