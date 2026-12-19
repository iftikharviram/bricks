from datetime import date
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models.accounting import Account
from app.models.financial_year import FinancialYear
from app.seeds.chart_of_accounts import seed_chart_of_accounts
from app.services.accounting_service import create_journal_entry
from app.services.financial_year_service import create_financial_year, close_financial_year


def test_journal_is_balanced_and_closed_year_is_immutable(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        seed_chart_of_accounts(db)
        year = create_financial_year(
            db, name="2025-26", start_date=date(2025, 7, 1), end_date=date(2026, 6, 30)
        )
        cash = db.query(Account).filter_by(code="1100").one()
        revenue = db.query(Account).filter_by(code="4100").one()
        entry = create_journal_entry(
            db, entry_date=date(2026, 1, 1), description="Smoke", lines=[
                {"account_id": cash.id, "debit": Decimal("100"), "credit": Decimal("0")},
                {"account_id": revenue.id, "debit": Decimal("0"), "credit": Decimal("100")},
            ]
        )
        assert entry.is_posted
        assert sum(x.debit for x in entry.lines) == sum(x.credit for x in entry.lines)
        close_financial_year(db, financial_year_id=year.id)
        db.commit()
        try:
            create_journal_entry(
                db, entry_date=date(2026, 2, 1), description="Blocked", lines=[
                    {"account_id": cash.id, "debit": Decimal("1"), "credit": Decimal("0")},
                    {"account_id": revenue.id, "debit": Decimal("0"), "credit": Decimal("1")},
                ]
            )
        except ValueError as exc:
            assert "closed" in str(exc).lower()
        else:
            raise AssertionError("Closed financial year accepted a new journal entry")
