from __future__ import annotations

from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.accounting import Account, JournalEntry, JournalEntryLine
from app.models.bhatta import BhattaBatch, BhattaBatchCostAllocation, BhattaBatchStatus
from app.models.inventory import InventoryItem
from app.models.production import ProductionCircle, ProductionCircleStatus
from app.models.labour import JamadaarCommission
from app.services.account_service import get_system_account
from app.services.accounting_service import create_journal_entry
from app.services.financial_year_guard import ensure_date_postable
from app.services.inventory_service import get_inventory_item, issue_stock, receive_stock

MONEY = Decimal("0.01")
UNIT_COST = Decimal("0.0001")
# Costs which are reasonable to capitalize into a Bhatta batch when the
# underlying expense has already been posted through the accounting ledger.
ALLOCATABLE_EXPENSE_CODES = {
    "5300": "jalai",
    "5600": "fuel",
    "5700": "electricity",
    "5800": "miscellaneous",
}
LABOUR_EXPENSE_CODES = {
    "5100": "thapaire",
    "5200": "bharai",
    "5400": "nakasi",
    "5500": "jamadaar_commission",
}


def _journal_cost(db: Session, journal_id: int) -> tuple[Decimal, str]:
    journal = db.get(JournalEntry, journal_id)
    if not journal or not journal.is_posted or journal.is_reversed:
        raise ValueError(f"Journal entry {journal_id} is not available for manufacturing allocation.")
    lines = db.scalars(select(JournalEntryLine).where(JournalEntryLine.journal_entry_id == journal_id)).all()
    cost = Decimal("0.00")
    category = None
    for line in lines:
        account = db.get(Account, line.account_id)
        if not account:
            continue
        code = account.code
        if code in ALLOCATABLE_EXPENSE_CODES and line.debit > 0:
            cost += Decimal(str(line.debit))
            category = ALLOCATABLE_EXPENSE_CODES[code]
    if cost <= 0 or category is None:
        raise ValueError(f"Journal entry {journal_id} is not an eligible manufacturing expense.")
    return cost.quantize(MONEY), category


def list_available_manufacturing_costs(db: Session, start_date: date | None = None, end_date: date | None = None):
    allocated = select(BhattaBatchCostAllocation.journal_entry_id).scalar_subquery()
    stmt = (
        select(JournalEntry, Account, JournalEntryLine)
        .join(JournalEntryLine, JournalEntryLine.journal_entry_id == JournalEntry.id)
        .join(Account, Account.id == JournalEntryLine.account_id)
        .where(
            JournalEntry.is_posted.is_(True),
            JournalEntry.is_reversed.is_(False),
            JournalEntryLine.debit > 0,
            Account.code.in_(list(ALLOCATABLE_EXPENSE_CODES)),
            ~JournalEntry.id.in_(allocated),
        )
        .order_by(JournalEntry.entry_date.desc(), JournalEntry.id.desc())
    )
    if start_date:
        stmt = stmt.where(JournalEntry.entry_date >= start_date)
    if end_date:
        stmt = stmt.where(JournalEntry.entry_date <= end_date)

    rows = db.execute(stmt).all()
    return [
        {
            "journal_entry_id": entry.id,
            "entry_number": entry.entry_number,
            "entry_date": entry.entry_date,
            "description": entry.description,
            "account_code": account.code,
            "cost_category": ALLOCATABLE_EXPENSE_CODES[account.code],
            "amount": line.debit,
        }
        for entry, account, line in rows
    ]


def _circle_cost_journals(db: Session, circle_id: int) -> list[tuple[JournalEntry, Decimal, str]]:
    commission_ids = select(JamadaarCommission.id).where(JamadaarCommission.production_circle_id == circle_id)
    rows = db.execute(
        select(JournalEntry, JournalEntryLine, Account)
        .join(JournalEntryLine, JournalEntryLine.journal_entry_id == JournalEntry.id)
        .join(Account, Account.id == JournalEntryLine.account_id)
        .where(
            (
                (JournalEntry.reference_type == "production_circle") & (JournalEntry.reference_id == circle_id)
                | (JournalEntry.reference_type == "jamadaar_commission") & JournalEntry.reference_id.in_(commission_ids)
            ),
            JournalEntry.is_posted.is_(True),
            JournalEntry.is_reversed.is_(False),
            JournalEntryLine.debit > 0,
            Account.code.in_(list(LABOUR_EXPENSE_CODES)),
        )
        .order_by(JournalEntry.id.asc())
    ).all()
    return [(entry, Decimal(str(line.debit)).quantize(MONEY), LABOUR_EXPENSE_CODES[account.code]) for entry, line, account in rows]


def _ensure_not_allocated(db: Session, journal_id: int):
    if db.scalar(select(BhattaBatchCostAllocation.id).where(BhattaBatchCostAllocation.journal_entry_id == journal_id)):
        raise ValueError(f"Journal entry {journal_id} has already been allocated to a Bhatta batch.")


def complete_bhatta_batch(
    db: Session,
    *,
    batch_number: str,
    batch_date: date,
    input_item_id: int,
    input_quantity: Decimal,
    output_item_id: int,
    output_quantity: Decimal,
    production_circle_id: int | None = None,
    cost_journal_entry_ids: list[int] | None = None,
    notes: str | None = None,
) -> BhattaBatch:
    ensure_date_postable(db, batch_date)
    cost_journal_entry_ids = cost_journal_entry_ids or []
    if input_quantity <= 0 or output_quantity <= 0:
        raise ValueError("Input and output quantities must be greater than zero.")
    if output_quantity > input_quantity:
        raise ValueError("Output quantity cannot exceed input quantity.")
    if input_item_id == output_item_id:
        raise ValueError("Input and output inventory items must be different.")
    if db.scalar(select(BhattaBatch.id).where(BhattaBatch.batch_number == batch_number)):
        raise ValueError(f"Bhatta batch {batch_number} already exists.")

    circle = None
    if production_circle_id is not None:
        circle = db.get(ProductionCircle, production_circle_id)
        if not circle:
            raise ValueError(f"Production circle {production_circle_id} not found.")
        if circle.status != ProductionCircleStatus.COMPLETED.value:
            raise ValueError("The production circle must be finalized before its costs can be capitalized into a Bhatta batch.")
        if circle.end_date and batch_date < circle.end_date:
            raise ValueError("Bhatta batch date cannot be before the production circle settlement date.")
        if db.scalar(select(BhattaBatch.id).where(BhattaBatch.production_circle_id == production_circle_id)):
            raise ValueError("This production circle has already been allocated to a Bhatta batch.")

    input_item = get_inventory_item(db, input_item_id)
    output_item = get_inventory_item(db, output_item_id)
    if input_item.item_type.lower() not in {"kachi", "kachi_eint", "kachi_eintain"}:
        raise ValueError("Input item must be a Kachi Eint inventory item.")
    if output_item.item_type.lower() not in {"pakki", "pakki_eint", "finished_brick", "finished"}:
        raise ValueError("Output item must be a Pakki Eint inventory item.")

    # Gather all costs before changing stock so a validation error rolls back cleanly.
    source_costs: list[tuple[JournalEntry, Decimal, str]] = []
    if circle:
        source_costs.extend(_circle_cost_journals(db, circle.id))
    for journal_id in cost_journal_entry_ids:
        _ensure_not_allocated(db, journal_id)
        cost, category = _journal_cost(db, journal_id)
        journal = db.get(JournalEntry, journal_id)
        source_costs.append((journal, cost, category))

    seen = set()
    for journal, _, _ in source_costs:
        if journal.id in seen:
            raise ValueError(f"Journal entry {journal.id} was selected more than once.")
        seen.add(journal.id)
        _ensure_not_allocated(db, journal.id)

    batch = BhattaBatch(
        batch_number=batch_number,
        batch_date=batch_date,
        input_item_id=input_item_id,
        production_circle_id=production_circle_id,
        input_quantity=input_quantity,
        output_item_id=output_item_id,
        output_quantity=output_quantity,
        wastage_quantity=input_quantity - output_quantity,
        status=BhattaBatchStatus.COMPLETED.value,
        notes=notes,
    )
    db.add(batch)
    db.flush()

    _, input_cost = issue_stock(
        db, item_id=input_item_id, quantity=input_quantity, movement_date=batch_date,
        reference_type="bhatta_batch", reference_id=batch.id,
        notes=f"Bhatta batch {batch_number} input",
    )
    manufacturing_cost = sum((cost for _, cost, _ in source_costs), Decimal("0.00")).quantize(MONEY)
    total_cost = (input_cost + manufacturing_cost).quantize(MONEY)
    output_unit_cost = (total_cost / output_quantity).quantize(UNIT_COST, rounding=ROUND_HALF_UP)

    receive_stock(
        db, item_id=output_item_id, quantity=output_quantity, unit_cost=output_unit_cost,
        movement_date=batch_date, reference_type="bhatta_batch", reference_id=batch.id,
        notes=f"Bhatta batch {batch_number} output; total cost {total_cost}",
    )

    batch.input_cost = input_cost
    batch.manufacturing_cost = manufacturing_cost
    batch.total_cost = total_cost
    batch.output_unit_cost = output_unit_cost
    db.flush()

    # Accounting spine: move Kachi inventory into WIP, capitalize selected
    # production expenses, then move the completed cost from WIP into inventory.
    inventory_account = get_system_account(db, "1300")
    wip_account = get_system_account(db, "1350")

    create_journal_entry(
        db,
        entry_date=batch_date,
        description=f"Bhatta input to WIP - batch {batch_number}",
        reference_type="bhatta_wip_input",
        reference_id=batch.id,
        lines=[
            {"account_id": wip_account.id, "debit": input_cost, "credit": Decimal("0")},
            {"account_id": inventory_account.id, "debit": Decimal("0"), "credit": input_cost},
        ],
    )

    if source_costs:
        reclass_lines = [{"account_id": wip_account.id, "debit": manufacturing_cost, "credit": Decimal("0")}]
        for journal, amount, _ in source_costs:
            # Resolve the actual expense account from the source journal.
            expense_line = db.scalar(
                select(JournalEntryLine).where(
                    JournalEntryLine.journal_entry_id == journal.id,
                    JournalEntryLine.debit > 0,
                ).order_by(JournalEntryLine.id.asc())
            )
            if not expense_line:
                raise ValueError(f"No expense line found in journal {journal.id}.")
            reclass_lines.append({"account_id": expense_line.account_id, "debit": Decimal("0"), "credit": amount})
            db.add(BhattaBatchCostAllocation(
                bhatta_batch_id=batch.id,
                journal_entry_id=journal.id,
                allocated_amount=amount,
                cost_category=next(cat for j, _, cat in source_costs if j.id == journal.id),
            ))
        create_journal_entry(
            db,
            entry_date=batch_date,
            description=f"Capitalize Bhatta manufacturing costs - batch {batch_number}",
            reference_type="bhatta_cost_reclass",
            reference_id=batch.id,
            lines=reclass_lines,
        )

    create_journal_entry(
        db,
        entry_date=batch_date,
        description=f"Transfer completed Bhatta cost to Pakki inventory - batch {batch_number}",
        reference_type="bhatta_wip_output",
        reference_id=batch.id,
        lines=[
            {"account_id": inventory_account.id, "debit": total_cost, "credit": Decimal("0")},
            {"account_id": wip_account.id, "debit": Decimal("0"), "credit": total_cost},
        ],
    )

    db.flush()
    return batch
