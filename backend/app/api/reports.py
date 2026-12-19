from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.accounting import Account, JournalEntry, JournalEntryLine

router = APIRouter(prefix="/api/reports", tags=["Reports"])


def _account_totals(db: Session, account_id: int, start_date: date | None = None, end_date: date | None = None):
    conditions = [
        JournalEntryLine.account_id == account_id,
        JournalEntry.is_posted.is_(True),
        JournalEntry.id == JournalEntryLine.journal_entry_id,
    ]
    if start_date:
        conditions.append(JournalEntry.entry_date >= start_date)
    if end_date:
        conditions.append(JournalEntry.entry_date <= end_date)

    debit = db.scalar(select(func.coalesce(func.sum(JournalEntryLine.debit), 0)).where(*conditions)) or 0
    credit = db.scalar(select(func.coalesce(func.sum(JournalEntryLine.credit), 0)).where(*conditions)) or 0
    return Decimal(str(debit)), Decimal(str(credit))


@router.get("/trial-balance")
def trial_balance(
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
):
    accounts = db.query(Account).filter(Account.is_active.is_(True)).order_by(Account.code).all()
    result = []
    for account in accounts:
        debit, credit = _account_totals(db, account.id, start_date, end_date)
        if debit or credit:
            result.append({
                "code": account.code,
                "name": account.name,
                "account_type": account.account_type,
                "debit": debit,
                "credit": credit,
            })

    total_debit = sum((r["debit"] for r in result), Decimal("0"))
    total_credit = sum((r["credit"] for r in result), Decimal("0"))
    return {
        "start_date": start_date,
        "end_date": end_date,
        "entries": [{"account_code": r["code"], "account_name": r["name"], "debit": str(r["debit"]), "credit": str(r["credit"])} for r in result],
        "total_debit": str(total_debit),
        "total_credit": str(total_credit),
        "is_balanced": total_debit == total_credit,
    }


@router.get("/general-ledger")
def general_ledger(
    account_id: int | None = None,
    party_id: int | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
):
    stmt = (
        db.query(JournalEntry, JournalEntryLine)
        .join(JournalEntryLine, JournalEntry.id == JournalEntryLine.journal_entry_id)
        .filter(JournalEntry.is_posted.is_(True))
    )
    if account_id:
        stmt = stmt.filter(JournalEntryLine.account_id == account_id)
    if party_id:
        stmt = stmt.filter(JournalEntryLine.party_id == party_id)
    if start_date:
        stmt = stmt.filter(JournalEntry.entry_date >= start_date)
    if end_date:
        stmt = stmt.filter(JournalEntry.entry_date <= end_date)

    rows = stmt.order_by(JournalEntry.entry_date, JournalEntry.id, JournalEntryLine.id).all()
    balance = Decimal("0")
    result = []
    for je, jel in rows:
        balance += Decimal(str(jel.debit)) - Decimal(str(jel.credit))
        result.append({
            "id": jel.id,
            "entry_date": je.entry_date,
            "entry_number": je.entry_number,
            "description": je.description,
            "debit": str(jel.debit),
            "credit": str(jel.credit),
            "balance": str(balance),
        })
    return result


@router.get("/profit-loss")
def profit_and_loss(
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
):
    revenue_accounts = db.query(Account).filter(Account.account_type == "revenue", Account.is_active.is_(True)).all()
    expense_accounts = db.query(Account).filter(Account.account_type == "expense", Account.is_active.is_(True)).all()

    revenue_items = []
    total_revenue = Decimal("0")
    for account in revenue_accounts:
        debit, credit = _account_totals(db, account.id, start_date, end_date)
        amount = credit - debit
        if amount:
            revenue_items.append({"account_name": account.name, "amount": str(amount)})
            total_revenue += amount

    expense_items = []
    total_expenses = Decimal("0")
    for account in expense_accounts:
        debit, credit = _account_totals(db, account.id, start_date, end_date)
        amount = debit - credit
        if amount:
            expense_items.append({"account_name": account.name, "amount": str(amount)})
            total_expenses += amount

    return {
        "start_date": start_date,
        "end_date": end_date,
        "revenue": revenue_items,
        "total_revenue": str(total_revenue),
        "expenses": expense_items,
        "total_expenses": str(total_expenses),
        "net_profit": str(total_revenue - total_expenses),
    }


@router.get("/balance-sheet")
def balance_sheet(
    as_of_date: date | None = None,
    db: Session = Depends(get_db),
):
    end_date = as_of_date
    accounts = db.query(Account).filter(Account.is_active.is_(True)).all()

    buckets = {"asset": [], "liability": [], "equity": []}
    totals = {"asset": Decimal("0"), "liability": Decimal("0"), "equity": Decimal("0")}

    for account in accounts:
        if account.account_type not in buckets:
            continue
        debit, credit = _account_totals(db, account.id, end_date=end_date)
        raw = debit - credit
        if account.account_type in {"liability", "equity"}:
            balance = -raw
        else:
            balance = raw
        if balance:
            buckets[account.account_type].append({
                "account_name": account.name,
                "amount": str(balance),
            })
            totals[account.account_type] += balance

    # Current-year profit is part of equity until an explicit closing entry is created.
    revenue_accounts = [a for a in accounts if a.account_type == "revenue"]
    expense_accounts = [a for a in accounts if a.account_type == "expense"]
    current_profit = Decimal("0")
    for account in revenue_accounts:
        debit, credit = _account_totals(db, account.id, end_date=end_date)
        current_profit += credit - debit
    for account in expense_accounts:
        debit, credit = _account_totals(db, account.id, end_date=end_date)
        current_profit -= debit - credit

    if current_profit:
        buckets["equity"].append({
            "account_name": "Current Period Profit / (Loss)",
            "amount": str(current_profit),
        })
        totals["equity"] += current_profit

    return {
        "as_of_date": end_date,
        "assets": buckets["asset"],
        "total_assets": str(totals["asset"]),
        "liabilities": buckets["liability"],
        "total_liabilities": str(totals["liability"]),
        "equity": buckets["equity"],
        "total_equity": str(totals["equity"]),
        "liabilities_plus_equity": str(totals["liability"] + totals["equity"]),
        "is_balanced": totals["asset"] == totals["liability"] + totals["equity"],
    }
