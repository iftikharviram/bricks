from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.time import utcnow
from app.models.accounting import Account, JournalEntry, JournalEntryLine
from app.models.financial_year import (
    AnnualClosing,
    AnnualClosingBalance,
    FinancialYear,
    FinancialYearStatus,
)
from app.models.production import ProductionCircle, ProductionCircleStatus


def create_financial_year(
    db: Session,
    *,
    name: str,
    start_date: date,
    end_date: date,
) -> FinancialYear:
    if end_date < start_date:
        raise ValueError("Financial year end date cannot be before start date.")

    if db.scalar(select(FinancialYear).where(FinancialYear.name == name)):
        raise ValueError(f"Financial year '{name}' already exists.")

    overlap = db.scalar(
        select(FinancialYear).where(
            FinancialYear.start_date <= end_date,
            FinancialYear.end_date >= start_date,
        )
    )
    if overlap:
        raise ValueError(
            f"Financial year overlaps existing year '{overlap.name}'."
        )

    year = FinancialYear(name=name, start_date=start_date, end_date=end_date)
    db.add(year)
    db.flush()
    return year


def _account_balance_until(
    db: Session,
    account_id: int,
    end_date: date,
) -> tuple[Decimal, Decimal, Decimal]:
    debit, credit = db.execute(
        select(
            func.coalesce(func.sum(JournalEntryLine.debit), 0),
            func.coalesce(func.sum(JournalEntryLine.credit), 0),
        )
        .join(JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id)
        .where(
            JournalEntryLine.account_id == account_id,
            JournalEntry.entry_date <= end_date,
            JournalEntry.is_posted.is_(True),
        )
    ).one()
    debit = Decimal(str(debit or 0))
    credit = Decimal(str(credit or 0))
    return debit, credit, debit - credit


def _party_balance_until(
    db: Session,
    account_id: int,
    party_id: int,
    end_date: date,
) -> tuple[Decimal, Decimal, Decimal]:
    debit, credit = db.execute(
        select(
            func.coalesce(func.sum(JournalEntryLine.debit), 0),
            func.coalesce(func.sum(JournalEntryLine.credit), 0),
        )
        .join(JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id)
        .where(
            JournalEntryLine.account_id == account_id,
            JournalEntryLine.party_id == party_id,
            JournalEntry.entry_date <= end_date,
            JournalEntry.is_posted.is_(True),
        )
    ).one()
    debit = Decimal(str(debit or 0))
    credit = Decimal(str(credit or 0))
    return debit, credit, debit - credit


def close_financial_year(
    db: Session,
    *,
    financial_year_id: int,
) -> AnnualClosing:
    year = db.scalar(
        select(FinancialYear)
        .where(FinancialYear.id == financial_year_id)
        .with_for_update()
    )
    if not year:
        raise ValueError(f"Financial year {financial_year_id} not found.")

    if year.status != FinancialYearStatus.OPEN.value:
        raise ValueError(f"Financial year '{year.name}' is already closed.")

    unfinished_circle = db.scalar(
        select(ProductionCircle).where(
            ProductionCircle.start_date <= year.end_date,
            (
                ProductionCircle.end_date.is_(None)
                | (ProductionCircle.end_date >= year.start_date)
            ),
            ProductionCircle.status != ProductionCircleStatus.COMPLETED.value,
        )
    )
    if unfinished_circle:
        raise ValueError(
            "Cannot close the year while an unfinished production circle "
            f"exists: {unfinished_circle.circle_number}."
        )

    if db.scalar(
        select(JournalEntry).where(
            JournalEntry.entry_date.between(year.start_date, year.end_date),
            JournalEntry.is_posted.is_(False),
        )
    ):
        raise ValueError("Cannot close the year while unposted journal entries exist in the year.")

    if db.scalar(select(AnnualClosing).where(AnnualClosing.financial_year_id == year.id)):
        raise ValueError("Annual closing already exists for this financial year.")

    revenue = db.scalar(
        select(func.coalesce(func.sum(JournalEntryLine.credit - JournalEntryLine.debit), 0))
        .join(JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id)
        .join(Account, Account.id == JournalEntryLine.account_id)
        .where(
            Account.account_type == "revenue",
            JournalEntry.entry_date.between(year.start_date, year.end_date),
            JournalEntry.is_posted.is_(True),
        )
    ) or 0
    expenses = db.scalar(
        select(func.coalesce(func.sum(JournalEntryLine.debit - JournalEntryLine.credit), 0))
        .join(JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id)
        .join(Account, Account.id == JournalEntryLine.account_id)
        .where(
            Account.account_type == "expense",
            JournalEntry.entry_date.between(year.start_date, year.end_date),
            JournalEntry.is_posted.is_(True),
        )
    ) or 0

    total_revenue = Decimal(str(revenue))
    total_expenses = Decimal(str(expenses))
    net_profit = total_revenue - total_expenses

    closing = AnnualClosing(
        financial_year_id=year.id,
        total_revenue=total_revenue,
        total_expenses=total_expenses,
        net_profit=net_profit,
        cash_balance=Decimal("0.00"),
    )
    db.add(closing)
    db.flush()

    accounts = db.scalars(select(Account).where(Account.is_active.is_(True))).all()
    cash_balance = Decimal("0.00")
    for account in accounts:
        debit, credit, balance = _account_balance_until(db, account.id, year.end_date)
        if debit == 0 and credit == 0:
            continue

        db.add(
            AnnualClosingBalance(
                annual_closing_id=closing.id,
                account_id=account.id,
                party_id=None,
                debit_total=debit,
                credit_total=credit,
                balance=balance,
            )
        )
        if account.code == "1100":
            cash_balance = balance

    closing.cash_balance = cash_balance

    # Store party-level balances for audit/opening-balance purposes.
    party_rows = db.execute(
        select(
            JournalEntryLine.account_id,
            JournalEntryLine.party_id,
        )
        .join(JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id)
        .where(
            JournalEntryLine.party_id.is_not(None),
            JournalEntry.entry_date <= year.end_date,
            JournalEntry.is_posted.is_(True),
        )
        .distinct()
    ).all()

    for account_id, party_id in party_rows:
        debit, credit, balance = _party_balance_until(
            db, account_id, party_id, year.end_date
        )
        if debit == 0 and credit == 0:
            continue
        db.add(
            AnnualClosingBalance(
                annual_closing_id=closing.id,
                account_id=account_id,
                party_id=party_id,
                debit_total=debit,
                credit_total=credit,
                balance=balance,
            )
        )

    year.status = FinancialYearStatus.CLOSED.value
    year.closed_at = utcnow()
    db.flush()
    return closing
