from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.financial_year import AnnualClosing, FinancialYear
from app.schemas import (
    AnnualClosingResponse,
    FinancialYearCreate,
    FinancialYearResponse,
)
from app.services.financial_year_service import (
    close_financial_year,
    create_financial_year,
)

router = APIRouter(prefix="/api/financial-years", tags=["Financial Years"])


@router.post("/", response_model=FinancialYearResponse)
def create_year(data: FinancialYearCreate, db: Session = Depends(get_db)):
    return create_financial_year(
        db,
        name=data.name,
        start_date=data.start_date,
        end_date=data.end_date,
    )


@router.get("/", response_model=list[FinancialYearResponse])
def list_years(db: Session = Depends(get_db)):
    return db.scalars(select(FinancialYear).order_by(FinancialYear.start_date.desc())).all()


@router.get("/{year_id}", response_model=FinancialYearResponse)
def get_year(year_id: int, db: Session = Depends(get_db)):
    year = db.get(FinancialYear, year_id)
    if not year:
        raise ValueError(f"Financial year {year_id} not found.")
    return year


@router.post("/{year_id}/close", response_model=AnnualClosingResponse)
def close_year(year_id: int, db: Session = Depends(get_db)):
    return close_financial_year(db, financial_year_id=year_id)


@router.get("/{year_id}/closing", response_model=AnnualClosingResponse)
def get_closing(year_id: int, db: Session = Depends(get_db)):
    closing = db.scalar(
        select(AnnualClosing).where(AnnualClosing.financial_year_id == year_id)
    )
    if not closing:
        raise ValueError(f"Annual closing for financial year {year_id} not found.")
    return closing
