from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.employee import Employee, EmployeeSalaryHistory
from app.services.payroll_service import process_monthly_payroll

router = APIRouter(prefix="/api/payroll", tags=["Payroll"])


@router.post("/process")
def process_payroll(
    employee_id: int,
    party_id: int,
    payroll_month: date,
    salary: Decimal,
    description: str | None = None,
    db: Session = Depends(get_db),
):
    result = process_monthly_payroll(
        db,
        employee_id=employee_id,
        party_id=party_id,
        payroll_month=payroll_month,
        salary=salary,
        description=description,
    )
    return result


@router.get("/history")
def payroll_history(
    employee_id: int | None = None,
    db: Session = Depends(get_db),
):
    stmt = db.query(EmployeeSalaryHistory)
    if employee_id:
        stmt = stmt.filter(
            EmployeeSalaryHistory.employee_id == employee_id
        )
    return stmt.order_by(
        EmployeeSalaryHistory.effective_from.desc()
    ).all()
