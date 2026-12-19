from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.accounting import Account


def get_system_account(
    db: Session,
    code: str,
) -> Account:

    stmt = select(Account).where(
        Account.code == code,
        Account.is_active.is_(True),
    )

    account = db.scalar(stmt)

    if not account:
        raise ValueError(
            f"Required system account {code} "
            "does not exist."
        )

    return account
