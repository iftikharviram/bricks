from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.employee import Employee
from app.schemas import EmployeeCreate, EmployeeResponse

router = APIRouter(prefix="/api/employees", tags=["Employees"])


@router.post("/", response_model=EmployeeResponse)
def create_employee(data: EmployeeCreate, db: Session = Depends(get_db)):
    employee = Employee(
        party_id=data.party_id,
        designation=data.designation,
        joining_date=data.joining_date,
    )
    db.add(employee)
    db.flush()
    return employee


@router.get("/", response_model=list[EmployeeResponse])
def list_employees(
    designation: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = db.query(Employee)
    if designation:
        stmt = stmt.filter(Employee.designation == designation)
    return stmt.filter(Employee.is_active.is_(True)).all()


@router.get("/{employee_id}", response_model=EmployeeResponse)
def get_employee(employee_id: int, db: Session = Depends(get_db)):
    employee = db.get(Employee, employee_id)
    if not employee:
        raise ValueError(f"Employee {employee_id} not found.")
    return employee


class EmployeeUpdate(BaseModel):
    designation: str | None = None


@router.put("/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: int,
    data: EmployeeUpdate,
    db: Session = Depends(get_db),
):
    employee = db.get(Employee, employee_id)
    if not employee:
        raise ValueError(f"Employee {employee_id} not found.")

    if data.designation is not None:
        employee.designation = data.designation

    db.flush()
    return employee


@router.delete("/{employee_id}")
def deactivate_employee(employee_id: int, db: Session = Depends(get_db)):
    employee = db.get(Employee, employee_id)
    if not employee:
        raise ValueError(f"Employee {employee_id} not found.")

    employee.is_active = False
    db.flush()

    return {"message": f"Employee {employee_id} deactivated."}
