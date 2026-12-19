from sqlalchemy.orm import Session

from app.seeds.chart_of_accounts import (
    seed_chart_of_accounts,
)


def initialize_database(db: Session) -> None:
    seed_chart_of_accounts(db)

    db.commit()
