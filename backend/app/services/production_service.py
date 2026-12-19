from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.labour import (
    LabourPaymentMethod,
    LabourType,
)
from app.models.production import (
    ProductionCircle,
    ProductionCircleStatus,
    ProductionRecord,
    ProductionStage,
)

from app.services.financial_year_guard import ensure_date_postable
from app.services.labour_service import (
    calculate_per_eint_earning,
    get_applicable_rate,
    get_labourer,
    validate_labour_payment_method,
)


def create_production_circle(
    db: Session,
    circle_number: str,
    start_date: date,
    notes: str | None = None,
) -> ProductionCircle:
    existing = db.query(ProductionCircle).filter(
        ProductionCircle.circle_number == circle_number
    ).first()

    if existing:
        raise ValueError(f"Circle {circle_number} already exists.")

    circle = ProductionCircle(
        circle_number=circle_number,
        start_date=start_date,
        status=ProductionCircleStatus.OPEN,
        notes=notes,
    )

    db.add(circle)
    db.flush()

    return circle


def create_production_record(
    db: Session,
    circle_id: int,
    labourer_id: int,
    production_date: date,
    quantity: Decimal,
    stage: ProductionStage,
    notes: str | None = None,
) -> ProductionRecord:
    circle = db.get(ProductionCircle, circle_id)

    if not circle:
        raise ValueError(f"Production circle {circle_id} not found.")

    ensure_date_postable(db, production_date)

    if production_date < circle.start_date:
        raise ValueError("Production date cannot be before the circle start date.")
    if circle.end_date is not None and production_date > circle.end_date:
        raise ValueError("Production date cannot be after the circle end date.")

    if circle.status != ProductionCircleStatus.OPEN:
        raise ValueError(
            "Production can only be entered in an open production circle."
        )

    labourer = get_labourer(db, labourer_id)

    expected_types = {
        ProductionStage.THAPAIRE: LabourType.THAPAIRE,
        ProductionStage.BHARAI: LabourType.BHARAI,
        ProductionStage.NAKASI: LabourType.NAKASI,
    }

    expected_type = expected_types.get(stage)

    if expected_type is None:
        raise ValueError("This production stage is not quantity-based.")

    if labourer.labour_type != expected_type:
        raise ValueError(
            f"Labourer {labourer_id} is {labourer.labour_type}, "
            f"but this entry requires {expected_type}."
        )

    validate_labour_payment_method(labourer, LabourPaymentMethod.PER_EINT)

    rate_record = get_applicable_rate(db, labourer_id, production_date)

    amount = calculate_per_eint_earning(quantity, rate_record.rate)

    record = ProductionRecord(
        production_circle_id=circle_id,
        labourer_id=labourer_id,
        stage=stage,
        production_date=production_date,
        quantity=quantity,
        rate=rate_record.rate,
        amount=amount,
        notes=notes,
    )

    db.add(record)
    db.flush()

    return record
