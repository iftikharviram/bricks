from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.accounting import Account


DEFAULT_ACCOUNTS = [
    # Assets
    {
        "code": "1000",
        "name": "Assets",
        "account_type": "asset",
        "parent_code": None,
    },
    {
        "code": "1100",
        "name": "Cash",
        "account_type": "asset",
        "parent_code": "1000",
    },
    {
        "code": "1200",
        "name": "Bank",
        "account_type": "asset",
        "parent_code": "1000",
    },
    {
        "code": "1300",
        "name": "Inventory",
        "account_type": "asset",
        "parent_code": "1000",
    },
    {
        "code": "1350",
        "name": "Bhatta Work in Process",
        "account_type": "asset",
        "parent_code": "1000",
    },
    {
        "code": "1400",
        "name": "Customer Receivables",
        "account_type": "asset",
        "parent_code": "1000",
    },
    {
        "code": "1500",
        "name": "Labour Advances",
        "account_type": "asset",
        "parent_code": "1000",
    },

    # Liabilities
    {
        "code": "2000",
        "name": "Liabilities",
        "account_type": "liability",
        "parent_code": None,
    },
    {
        "code": "2100",
        "name": "Labour Payables",
        "account_type": "liability",
        "parent_code": "2000",
    },
    {
        "code": "2200",
        "name": "Supplier Payables",
        "account_type": "liability",
        "parent_code": "2000",
    },
    {
        "code": "2300",
        "name": "Jamadaar Payables",
        "account_type": "liability",
        "parent_code": "2000",
    },
    {
        "code": "2400",
        "name": "Employee Payables",
        "account_type": "liability",
        "parent_code": "2000",
    },

    # Equity
    {
        "code": "3000",
        "name": "Equity",
        "account_type": "equity",
        "parent_code": None,
    },
    {
        "code": "3100",
        "name": "Owner Capital",
        "account_type": "equity",
        "parent_code": "3000",
    },
    {
        "code": "3200",
        "name": "Owner Drawings",
        "account_type": "equity",
        "parent_code": "3000",
    },

    # Revenue
    {
        "code": "4000",
        "name": "Revenue",
        "account_type": "revenue",
        "parent_code": None,
    },
    {
        "code": "4100",
        "name": "Brick Sales",
        "account_type": "revenue",
        "parent_code": "4000",
    },

    # Expenses
    {
        "code": "5000",
        "name": "Expenses",
        "account_type": "expense",
        "parent_code": None,
    },
    {
        "code": "5100",
        "name": "Thapaire Labour Cost",
        "account_type": "expense",
        "parent_code": "5000",
    },
    {
        "code": "5200",
        "name": "Bharai Labour Cost",
        "account_type": "expense",
        "parent_code": "5000",
    },
    {
        "code": "5300",
        "name": "Jalai Labour Cost",
        "account_type": "expense",
        "parent_code": "5000",
    },
    {
        "code": "5310",
        "name": "Employee Salary Expense",
        "account_type": "expense",
        "parent_code": "5000",
    },
    {
        "code": "5400",
        "name": "Nakasi Labour Cost",
        "account_type": "expense",
        "parent_code": "5000",
    },
    {
        "code": "5500",
        "name": "Jamadaar Commission",
        "account_type": "expense",
        "parent_code": "5000",
    },
    {
        "code": "5600",
        "name": "Fuel Expense",
        "account_type": "expense",
        "parent_code": "5000",
    },
    {
        "code": "5700",
        "name": "Electricity Expense",
        "account_type": "expense",
        "parent_code": "5000",
    },
    {
        "code": "5800",
        "name": "Miscellaneous Expense",
        "account_type": "expense",
        "parent_code": "5000",
    },
    {
        "code": "5900",
        "name": "Cost of Goods Sold",
        "account_type": "expense",
        "parent_code": "5000",
    },
]


def seed_chart_of_accounts(db: Session) -> None:
    accounts_by_code: dict[str, Account] = {}

    for data in DEFAULT_ACCOUNTS:
        existing = db.scalar(
            select(Account).where(
                Account.code == data["code"]
            )
        )

        if existing:
            accounts_by_code[data["code"]] = existing
            continue

        account = Account(
            code=data["code"],
            name=data["name"],
            account_type=data["account_type"],
            is_system=True,
            is_active=True,
        )

        db.add(account)
        db.flush()

        accounts_by_code[data["code"]] = account

    for data in DEFAULT_ACCOUNTS:
        parent_code = data["parent_code"]

        if not parent_code:
            continue

        account = accounts_by_code[data["code"]]
        parent = accounts_by_code[parent_code]

        if account.parent_id != parent.id:
            account.parent_id = parent.id

    db.flush()
