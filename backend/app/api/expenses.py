from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.accounting import Account
from app.models.expense import Expense, ExpenseCategory
from app.schemas import (
    ExpenseCategoryCreate,
    ExpenseCategoryResponse,
    ExpenseCreate,
    ExpenseResponse,
)
from app.services.accounting_service import create_journal_entry

router = APIRouter(prefix="/api/expenses", tags=["Expenses"])


# ── Expense Categories ───────────────────────────────


@router.post("/categories", response_model=ExpenseCategoryResponse)
def create_category(
    data: ExpenseCategoryCreate,
    db: Session = Depends(get_db),
):
    category = ExpenseCategory(
        name=data.name,
        description=data.description,
        expense_account_id=data.expense_account_id,
    )
    db.add(category)
    db.flush()
    return category


@router.get("/categories", response_model=list[ExpenseCategoryResponse])
def list_categories(db: Session = Depends(get_db)):
    return db.query(ExpenseCategory).filter(
        ExpenseCategory.is_active.is_(True)
    ).all()


# ── Expenses ─────────────────────────────────────────


@router.post("/", response_model=ExpenseResponse)
def create_expense(data: ExpenseCreate, db: Session = Depends(get_db)):
    category = db.get(ExpenseCategory, data.category_id)
    if not category:
        raise ValueError(f"Category {data.category_id} not found.")

    expense = Expense(
        expense_date=data.expense_date,
        category_id=data.category_id,
        party_id=data.party_id,
        amount=data.amount,
        payment_method=data.payment_method,
        description=data.description,
    )
    db.add(expense)
    db.flush()

    cash_account_code = "1200" if data.payment_method.lower() == "bank" else "1100"
    cash_account = db.query(Account).filter(
        Account.code == cash_account_code
    ).first()
    if not cash_account:
        raise ValueError(f"Payment account {cash_account_code} not found.")

    create_journal_entry(
        db,
        entry_date=data.expense_date,
        description=data.description or f"Expense: {category.name}",
        reference_type="expense",
        reference_id=expense.id,
        lines=[
            {
                "account_id": category.expense_account_id,
                "debit": data.amount,
                "credit": Decimal("0"),
            },
            {
                "account_id": cash_account.id,
                "debit": Decimal("0"),
                "credit": data.amount,
            },
        ],
    )

    return expense


@router.get("/", response_model=list[ExpenseResponse])
def list_expenses(
    category_id: int | None = None,
    db: Session = Depends(get_db),
):
    stmt = db.query(Expense)
    if category_id:
        stmt = stmt.filter(Expense.category_id == category_id)
    return stmt.order_by(Expense.expense_date.desc()).all()
