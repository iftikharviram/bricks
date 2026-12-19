from __future__ import annotations

from datetime import date
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.financial_year import FinancialYear, FinancialYearStatus


def ensure_date_postable(db: Session, transaction_date: date) -> None:
    """Reject financial activity dated inside a closed financial year.

    Dates outside a configured financial year remain allowed so the system can
    be introduced before the first year is configured. Once a date belongs to
    a year, that year's status controls posting.
    """
    year = db.scalar(
        select(FinancialYear).where(
            FinancialYear.start_date <= transaction_date,
            FinancialYear.end_date >= transaction_date,
        )
    )
    if year and year.status == FinancialYearStatus.CLOSED.value:
        raise ValueError(
            f"Financial year '{year.name}' is closed. "
            f"No new transaction dated {transaction_date} can be posted."
        )
