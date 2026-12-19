from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.accounting import Account
from app.models.inventory import InventoryItem
from app.models.sales import Customer, Sale, SaleItem, Supplier, Purchase
from app.models.party import Party
from app.schemas import (
    CustomerCreate,
    CustomerResponse,
    PurchaseCreate,
    PurchaseResponse,
    SaleCreate,
    SaleResponse,
    SupplierCreate,
    SupplierResponse,
)
from app.services.accounting_service import create_journal_entry
from app.services.inventory_service import issue_stock, receive_stock

router = APIRouter(prefix="/api/sales", tags=["Sales"])


def _account(db: Session, code: str) -> Account:
    account = db.query(Account).filter(Account.code == code).first()
    if not account:
        raise ValueError(f"Required system account {code} is not configured.")
    return account


@router.post("/customers", response_model=CustomerResponse)
def create_customer(data: CustomerCreate, db: Session = Depends(get_db)):
    customer = Customer(party_id=data.party_id, credit_limit=data.credit_limit)
    db.add(customer)
    db.flush()
    return customer


@router.get("/customers", response_model=list[CustomerResponse])
def list_customers(db: Session = Depends(get_db)):
    return db.query(Customer).filter(Customer.is_active.is_(True)).all()


@router.get("/customers/available")
def list_available_customers(db: Session = Depends(get_db)):
    rows = (db.query(Customer, Party)
        .join(Party, Party.id == Customer.party_id)
        .filter(Customer.is_active.is_(True), Party.is_active.is_(True))
        .order_by(Party.name.asc()).all())
    return [{"id": c.id, "party_id": p.id, "name": p.name, "phone": p.phone, "credit_limit": c.credit_limit} for c, p in rows]


@router.post("/customers/from-party/{party_id}")
def create_customer_from_party(party_id: int, db: Session = Depends(get_db)):
    party = db.get(Party, party_id)
    if not party:
        raise ValueError(f"Party {party_id} not found.")
    existing = db.query(Customer).filter(Customer.party_id == party_id).first()
    if existing:
        return existing
    customer = Customer(party_id=party_id, credit_limit=Decimal("0"))
    db.add(customer)
    db.flush()
    return customer


@router.post("/", response_model=SaleResponse)
def create_sale(data: SaleCreate, db: Session = Depends(get_db)):
    if data.total_amount <= 0:
        raise ValueError("Sale total must be greater than zero.")
    if data.paid_amount < 0 or data.paid_amount > data.total_amount:
        raise ValueError("Paid amount must be between zero and the sale total.")
    if not data.items:
        raise ValueError("A sale must contain at least one item.")

    customer = db.get(Customer, data.customer_id)
    if not customer:
        raise ValueError(f"Customer {data.customer_id} not found.")

    calculated_total = sum((item.amount for item in data.items), Decimal("0"))
    if calculated_total != data.total_amount:
        raise ValueError("Sale total must equal the sum of sale item amounts.")

    cash_account = _account(db, "1100")
    receivable_account = _account(db, "1400")
    sales_account = _account(db, "4100")
    cogs_account = _account(db, "5900")
    inventory_account = _account(db, "1300")

    sale = Sale(
        customer_id=data.customer_id,
        sale_date=data.sale_date,
        sale_type=data.sale_type,
        total_amount=data.total_amount,
        paid_amount=data.paid_amount,
        notes=data.notes,
    )
    db.add(sale)
    db.flush()

    cogs_total = Decimal("0")
    for item_data in data.items:
        if item_data.quantity <= 0 or item_data.rate < 0 or item_data.amount <= 0:
            raise ValueError("Sale item quantity, rate and amount must be valid.")

        inventory_item = None
        if item_data.inventory_item_id is not None:
            inventory_item = db.get(InventoryItem, item_data.inventory_item_id)
            if not inventory_item:
                raise ValueError(f"Inventory item {item_data.inventory_item_id} not found.")
            if inventory_item.name != item_data.brick_type:
                raise ValueError("Sale item brick_type must match the inventory item name.")

        item = SaleItem(
            sale_id=sale.id,
            brick_type=item_data.brick_type,
            inventory_item_id=item_data.inventory_item_id,
            quantity=item_data.quantity,
            rate=item_data.rate,
            amount=item_data.amount,
        )
        db.add(item)
        db.flush()

        if inventory_item is not None:
            _, item_cogs = issue_stock(
                db,
                item_id=inventory_item.id,
                quantity=item_data.quantity,
                movement_date=data.sale_date,
                reference_type="sale",
                reference_id=sale.id,
                notes=f"Sale #{sale.id}",
            )
            cogs_total += item_cogs

    db.flush()

    balance = data.total_amount - data.paid_amount
    lines = []
    if data.paid_amount > 0:
        lines.append({"account_id": cash_account.id, "debit": data.paid_amount, "credit": Decimal("0")})
    if balance > 0:
        lines.append({"account_id": receivable_account.id, "party_id": customer.party_id, "debit": balance, "credit": Decimal("0")})
    lines.append({"account_id": sales_account.id, "debit": Decimal("0"), "credit": data.total_amount})

    create_journal_entry(
        db,
        entry_date=data.sale_date,
        description=f"Sale #{sale.id}",
        reference_type="sale",
        reference_id=sale.id,
        lines=lines,
    )

    if cogs_total > 0:
        create_journal_entry(
            db,
            entry_date=data.sale_date,
            description=f"Cost of goods sold for sale #{sale.id}",
            reference_type="sale_cogs",
            reference_id=sale.id,
            lines=[
                {"account_id": cogs_account.id, "debit": cogs_total, "credit": Decimal("0")},
                {"account_id": inventory_account.id, "debit": Decimal("0"), "credit": cogs_total},
            ],
        )

    return sale


@router.get("/", response_model=list[SaleResponse])
def list_sales(db: Session = Depends(get_db)):
    return db.query(Sale).order_by(Sale.id.desc()).all()


@router.post("/suppliers", response_model=SupplierResponse)
def create_supplier(data: SupplierCreate, db: Session = Depends(get_db)):
    supplier = Supplier(party_id=data.party_id, company_name=data.company_name)
    db.add(supplier)
    db.flush()
    return supplier


@router.get("/suppliers", response_model=list[SupplierResponse])
def list_suppliers(db: Session = Depends(get_db)):
    return db.query(Supplier).filter(Supplier.is_active.is_(True)).all()


@router.get("/suppliers/available")
def list_available_suppliers(db: Session = Depends(get_db)):
    rows = (db.query(Supplier, Party)
        .join(Party, Party.id == Supplier.party_id)
        .filter(Supplier.is_active.is_(True), Party.is_active.is_(True))
        .order_by(Party.name.asc()).all())
    return [{"id": s.id, "party_id": p.id, "name": p.name, "phone": p.phone, "company_name": s.company_name} for s, p in rows]


@router.post("/suppliers/from-party/{party_id}")
def create_supplier_from_party(party_id: int, db: Session = Depends(get_db)):
    party = db.get(Party, party_id)
    if not party:
        raise ValueError(f"Party {party_id} not found.")
    existing = db.query(Supplier).filter(Supplier.party_id == party_id).first()
    if existing:
        return existing
    supplier = Supplier(party_id=party_id, company_name=party.name)
    db.add(supplier)
    db.flush()
    return supplier


@router.post("/purchases", response_model=PurchaseResponse)
def create_purchase(data: PurchaseCreate, db: Session = Depends(get_db)):
    if data.total_amount <= 0:
        raise ValueError("Purchase total must be greater than zero.")
    if data.quantity <= 0 or data.rate < 0:
        raise ValueError("Purchase quantity must be greater than zero and rate cannot be negative.")
    if data.paid_amount < 0 or data.paid_amount > data.total_amount:
        raise ValueError("Paid amount must be between zero and the purchase total.")
    if data.quantity * data.rate != data.total_amount:
        raise ValueError("Purchase total must equal quantity multiplied by rate.")
    if data.inventory_item_id is None:
        raise ValueError("inventory_item_id is required for a stock purchase.")

    supplier = db.get(Supplier, data.supplier_id)
    if not supplier:
        raise ValueError(f"Supplier {data.supplier_id} not found.")
    inventory_item = db.get(InventoryItem, data.inventory_item_id)
    if not inventory_item:
        raise ValueError(f"Inventory item {data.inventory_item_id} not found.")

    purchase = Purchase(
        supplier_id=data.supplier_id,
        inventory_item_id=data.inventory_item_id,
        purchase_date=data.purchase_date,
        item_description=data.item_description,
        quantity=data.quantity,
        rate=data.rate,
        total_amount=data.total_amount,
        paid_amount=data.paid_amount,
        notes=data.notes,
    )
    db.add(purchase)
    db.flush()

    receive_stock(
        db,
        item_id=inventory_item.id,
        quantity=data.quantity,
        unit_cost=data.rate,
        movement_date=data.purchase_date,
        reference_type="purchase",
        reference_id=purchase.id,
        notes=f"Purchase #{purchase.id}",
    )

    cash_account = _account(db, "1100")
    payable_account = _account(db, "2200")
    inventory_account = _account(db, "1300")

    remaining = data.total_amount - data.paid_amount
    lines = [
        {"account_id": inventory_account.id, "debit": data.total_amount, "credit": Decimal("0")},
    ]
    if data.paid_amount > 0:
        lines.append({"account_id": cash_account.id, "debit": Decimal("0"), "credit": data.paid_amount})
    if remaining > 0:
        lines.append({"account_id": payable_account.id, "party_id": supplier.party_id, "debit": Decimal("0"), "credit": remaining})

    create_journal_entry(
        db,
        entry_date=data.purchase_date,
        description=f"Purchase #{purchase.id}: {data.item_description}",
        reference_type="purchase",
        reference_id=purchase.id,
        lines=lines,
    )

    return purchase


@router.get("/purchases", response_model=list[PurchaseResponse])
def list_purchases(db: Session = Depends(get_db)):
    return db.query(Purchase).order_by(Purchase.id.desc()).all()
