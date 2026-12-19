CHART_OF_ACCOUNTS = [
    # Assets
    {"code": "1000", "name": "Assets", "account_type": "asset", "parent_code": None, "is_system": True},
    {"code": "1100", "name": "Cash", "account_type": "asset", "parent_code": "1000", "is_system": True},
    {"code": "1200", "name": "Bank", "account_type": "asset", "parent_code": "1000", "is_system": False},
    {"code": "1300", "name": "Inventory", "account_type": "asset", "parent_code": "1000", "is_system": False},
    {"code": "1400", "name": "Receivables", "account_type": "asset", "parent_code": "1000", "is_system": True},
    {"code": "1500", "name": "Labour Advances", "account_type": "asset", "parent_code": "1000", "is_system": True},

    # Liabilities
    {"code": "2000", "name": "Liabilities", "account_type": "liability", "parent_code": None, "is_system": True},
    {"code": "2100", "name": "Labour Payables", "account_type": "liability", "parent_code": "2000", "is_system": True},
    {"code": "2200", "name": "Supplier Payables", "account_type": "liability", "parent_code": "2000", "is_system": True},
    {"code": "2300", "name": "Jamadaar Payables", "account_type": "liability", "parent_code": "2000", "is_system": True},

    # Equity
    {"code": "3000", "name": "Equity", "account_type": "equity", "parent_code": None, "is_system": True},
    {"code": "3100", "name": "Owner Capital", "account_type": "equity", "parent_code": "3000", "is_system": True},
    {"code": "3200", "name": "Owner Drawings", "account_type": "equity", "parent_code": "3000", "is_system": False},

    # Revenue
    {"code": "4000", "name": "Revenue", "account_type": "revenue", "parent_code": None, "is_system": True},
    {"code": "4100", "name": "Brick Sales", "account_type": "revenue", "parent_code": "4000", "is_system": True},

    # Expenses
    {"code": "5000", "name": "Expenses", "account_type": "expense", "parent_code": None, "is_system": True},
    {"code": "5100", "name": "Thapaire Labour", "account_type": "expense", "parent_code": "5000", "is_system": True},
    {"code": "5200", "name": "Bharai Labour", "account_type": "expense", "parent_code": "5000", "is_system": True},
    {"code": "5300", "name": "Jalai Salary", "account_type": "expense", "parent_code": "5000", "is_system": True},
    {"code": "5400", "name": "Nakasi Labour", "account_type": "expense", "parent_code": "5000", "is_system": True},
    {"code": "5500", "name": "Jamadaar Commission", "account_type": "expense", "parent_code": "5000", "is_system": True},
    {"code": "5600", "name": "Fuel", "account_type": "expense", "parent_code": "5000", "is_system": False},
    {"code": "5700", "name": "Electricity", "account_type": "expense", "parent_code": "5000", "is_system": False},
    {"code": "5800", "name": "Miscellaneous", "account_type": "expense", "parent_code": "5000", "is_system": False},
]
