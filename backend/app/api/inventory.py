from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.inventory import InventoryItem, StockMovement
from app.services.inventory_service import receive_stock, issue_stock, get_stock_valuation
from app.schemas import InventoryItemCreate, InventoryItemResponse, StockMovementCreate, StockMovementResponse

router = APIRouter(prefix="/api/inventory", tags=["Inventory"])


@router.post("/items", response_model=InventoryItemResponse)
def create_item(data: InventoryItemCreate, db: Session = Depends(get_db)):
    item = InventoryItem(
        name=data.name,
        item_type=data.item_type,
        unit=data.unit,
    )
    db.add(item)
    db.flush()
    return item


@router.get("/items", response_model=list[InventoryItemResponse])
def list_items(db: Session = Depends(get_db)):
    return db.query(InventoryItem).filter(
        InventoryItem.is_active.is_(True)
    ).all()


@router.get("/items/{item_id}", response_model=InventoryItemResponse)
def get_item(item_id: int, db: Session = Depends(get_db)):
    item = db.get(InventoryItem, item_id)
    if not item:
        raise ValueError(f"Item {item_id} not found.")
    return item


@router.put("/items/{item_id}", response_model=InventoryItemResponse)
def update_item(
    item_id: int,
    data: InventoryItemCreate,
    db: Session = Depends(get_db),
):
    item = db.get(InventoryItem, item_id)
    if not item:
        raise ValueError(f"Item {item_id} not found.")

    item.name = data.name
    item.item_type = data.item_type
    item.unit = data.unit
    db.flush()
    return item


@router.delete("/items/{item_id}")
def deactivate_item(item_id: int, db: Session = Depends(get_db)):
    item = db.get(InventoryItem, item_id)
    if not item:
        raise ValueError(f"Item {item_id} not found.")

    item.is_active = False
    db.flush()

    return {"message": f"Item {item.name} deactivated."}


@router.post("/movements", response_model=StockMovementResponse)
def create_movement(data: StockMovementCreate, db: Session = Depends(get_db)):
    if data.movement_type == "in":
        return receive_stock(
            db,
            item_id=data.inventory_item_id,
            quantity=data.quantity,
            unit_cost=data.unit_cost,
            movement_date=data.movement_date,
            reference_type=data.reference_type,
            reference_id=data.reference_id,
            notes=data.notes,
        )

    if data.movement_type == "out":
        movement, _ = issue_stock(
            db,
            item_id=data.inventory_item_id,
            quantity=data.quantity,
            movement_date=data.movement_date,
            reference_type=data.reference_type,
            reference_id=data.reference_id,
            notes=data.notes,
        )
        return movement

    raise ValueError(f"Invalid movement type: {data.movement_type}")


@router.get("/movements")
def list_movements(
    item_id: int | None = None,
    db: Session = Depends(get_db),
):
    stmt = db.query(StockMovement)
    if item_id:
        stmt = stmt.filter(StockMovement.inventory_item_id == item_id)
    return stmt.order_by(StockMovement.movement_date.desc()).all()


@router.get("/stock")
def get_stock(db: Session = Depends(get_db)):
    items = db.query(InventoryItem).filter(
        InventoryItem.is_active.is_(True)
    ).all()

    return [
        {
            "id": item.id,
            "name": item.name,
            "item_type": item.item_type,
            "current_stock": item.current_stock,
            "average_cost": item.average_cost,
            "unit": item.unit,
        }
        for item in items
    ]


@router.get("/valuation")
def get_valuation(db: Session = Depends(get_db)):
    return {"inventory_value": get_stock_valuation(db)}
