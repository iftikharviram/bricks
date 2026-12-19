from __future__ import annotations

from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.inventory import InventoryItem, StockMovement

MONEY = Decimal("0.01")
UNIT_COST = Decimal("0.0001")


def _d(value: Decimal | int | float | str | None) -> Decimal:
    return Decimal(str(value or "0"))


def get_inventory_item(db: Session, item_id: int) -> InventoryItem:
    item = db.get(InventoryItem, item_id)
    if not item:
        raise ValueError(f"Inventory item {item_id} not found.")
    if not item.is_active:
        raise ValueError(f"Inventory item {item_id} is inactive.")
    return item


def receive_stock(
    db: Session,
    *,
    item_id: int,
    quantity: Decimal,
    unit_cost: Decimal,
    movement_date: date,
    reference_type: str | None = None,
    reference_id: int | None = None,
    notes: str | None = None,
) -> StockMovement:
    quantity = _d(quantity)
    unit_cost = _d(unit_cost)
    if quantity <= 0:
        raise ValueError("Received quantity must be greater than zero.")
    if unit_cost < 0:
        raise ValueError("Unit cost cannot be negative.")

    item = get_inventory_item(db, item_id)
    old_qty = _d(item.current_stock)
    old_cost = _d(item.average_cost)
    new_qty = old_qty + quantity

    if new_qty > 0:
        total_cost = (old_qty * old_cost) + (quantity * unit_cost)
        item.average_cost = (total_cost / new_qty).quantize(UNIT_COST, rounding=ROUND_HALF_UP)

    item.current_stock = new_qty

    movement = StockMovement(
        inventory_item_id=item.id,
        movement_date=movement_date,
        movement_type="in",
        quantity=quantity,
        unit_cost=unit_cost,
        total_cost=(quantity * unit_cost).quantize(MONEY, rounding=ROUND_HALF_UP),
        reference_type=reference_type,
        reference_id=reference_id,
        notes=notes,
    )
    db.add(movement)
    db.flush()
    return movement


def issue_stock(
    db: Session,
    *,
    item_id: int,
    quantity: Decimal,
    movement_date: date,
    reference_type: str | None = None,
    reference_id: int | None = None,
    notes: str | None = None,
) -> tuple[StockMovement, Decimal]:
    quantity = _d(quantity)
    if quantity <= 0:
        raise ValueError("Issued quantity must be greater than zero.")

    item = get_inventory_item(db, item_id)
    available = _d(item.current_stock)
    if quantity > available:
        raise ValueError(
            f"Insufficient stock for {item.name}: "
            f"{available} {item.unit} available, {quantity} requested."
        )

    unit_cost = _d(item.average_cost)
    total_cost = (quantity * unit_cost).quantize(MONEY, rounding=ROUND_HALF_UP)
    item.current_stock = available - quantity

    movement = StockMovement(
        inventory_item_id=item.id,
        movement_date=movement_date,
        movement_type="out",
        quantity=quantity,
        unit_cost=unit_cost,
        total_cost=total_cost,
        reference_type=reference_type,
        reference_id=reference_id,
        notes=notes,
    )
    db.add(movement)
    db.flush()
    return movement, total_cost


def get_stock_valuation(db: Session) -> Decimal:
    items = db.scalars(
        select(InventoryItem).where(InventoryItem.is_active.is_(True))
    ).all()
    return sum(
        (_d(item.current_stock) * _d(item.average_cost) for item in items),
        Decimal("0"),
    ).quantize(MONEY, rounding=ROUND_HALF_UP)
