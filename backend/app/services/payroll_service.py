from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.employee import Employee, EmployeeSalaryHistory
from app.models.labour import LabourType
from app.models.accounting import Account, JournalEntry
from app.models.employee import PayrollRecord
from app.services.accounting_service import create_journal_entry
from app.services.financial_year_guard import ensure_date_postable


def get_applicable_salary(
    db: Session,
    employee_id: int,
    effective_date: date,
) -> Decimal:
    stmt = (
        select(EmployeeSalaryHistory)
        .where(
            EmployeeSalaryHistory.employee_id == employee_id,
            EmployeeSalaryHistory.effective_from <= effective_date,
            (
                (EmployeeSalaryHistory.effective_to.is_(None))
                | (EmployeeSalaryHistory.effective_to >= effective_date)
            ),
        )
        .order_by(EmployeeSalaryHistory.effective_from.desc())
    )

    record = db.scalar(stmt)

    if not record:
        raise ValueError(
            f"No salary found for employee {employee_id} "
            f"on {effective_date}."
        )

    return record.salary


def process_monthly_payroll(
    db: Session,
    *,
    employee_id: int,
    party_id: int,
    payroll_month: date,
    salary: Decimal,
    description: str | None = None,
) -> dict:
    month_start = payroll_month.replace(day=1)
    ensure_date_postable(db, month_start)

    employee = db.get(Employee, employee_id)
    if not employee:
        raise ValueError(f"Employee {employee_id} not found.")
    if employee.party_id != party_id:
        raise ValueError("party_id does not belong to the employee.")

    if salary <= 0:
        raise ValueError("Salary must be greater than zero.")

    existing = db.scalar(select(PayrollRecord).where(
        PayrollRecord.employee_id == employee_id,
        PayrollRecord.payroll_month == month_start,
    ))
    if existing:
        raise ValueError("Payroll has already been processed for this employee and month.")

    salary_history = EmployeeSalaryHistory(
        employee_id=employee_id, salary=salary, effective_from=month_start,
    )
    db.add(salary_history)
    db.flush()

    salary_account = db.query(Account).filter(Account.code == "5310").first()
    payable_account = db.query(Account).filter(Account.code == "2400").first()
    if not salary_account or not payable_account:
        raise ValueError("Employee salary accounts are missing. Run the latest seed/migration.")

    entry_desc = description or f"Monthly salary for {employee.designation}"

    create_journal_entry(
        db,
        entry_date=month_start,
        description=entry_desc,
        reference_type="salary",
        reference_id=salary_history.id,
        lines=[
            {
                "account_id": salary_account.id,
                "debit": salary,
                "credit": Decimal("0"),
            },
            {
                "account_id": payable_account.id,
                "party_id": party_id,
                "debit": Decimal("0"),
                "credit": salary,
            },
        ],
    )

    entry = db.scalar(select(JournalEntry).where(
        JournalEntry.reference_type == "salary",
        JournalEntry.reference_id == salary_history.id,
    ))
    record = PayrollRecord(
        employee_id=employee_id, party_id=party_id, payroll_month=month_start,
        gross_salary=salary, paid_amount=Decimal("0.00"),
        journal_entry_id=entry.id if entry else None,
    )
    db.add(record)
    db.flush()
    return {"employee_id": employee_id, "payroll_month": month_start, "salary": salary, "status": "recorded", "payroll_id": record.id}
