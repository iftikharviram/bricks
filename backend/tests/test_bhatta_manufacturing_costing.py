from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models.accounting import Account, JournalEntry, JournalEntryLine
from app.models.bhatta import BhattaBatchCostAllocation
from app.models.inventory import InventoryItem
from app.seeds.chart_of_accounts import seed_chart_of_accounts
from app.services.accounting_service import create_journal_entry
from app.services.bhatta_service import complete_bhatta_batch
from app.services.inventory_service import receive_stock


def account(db, code):
    return db.scalar(select(Account).where(Account.code == code))


def test_bhatta_capitalizes_existing_manufacturing_expense(db_session):
    seed_chart_of_accounts(db_session)
    kachi = InventoryItem(name="Kachi", item_type="kachi", unit="eint")
    pakki = InventoryItem(name="Pakki", item_type="pakki", unit="eint")
    db_session.add_all([kachi, pakki])
    db_session.flush()
    receive_stock(
        db_session, item_id=kachi.id, quantity=Decimal("100000"),
        unit_cost=Decimal("2"), movement_date=date(2026, 9, 1),
        reference_type="opening_stock",
    )

    expense = create_journal_entry(
        db_session,
        entry_date=date(2026, 9, 1),
        description="Jalai cost for batch",
        reference_type="expense",
        reference_id=999,
        lines=[
            {"account_id": account(db_session, "5300").id, "debit": Decimal("10000"), "credit": Decimal("0")},
            {"account_id": account(db_session, "1100").id, "debit": Decimal("0"), "credit": Decimal("10000")},
        ],
    )

    batch = complete_bhatta_batch(
        db_session,
        batch_number="B-TEST-001",
        batch_date=date(2026, 9, 2),
        input_item_id=kachi.id,
        input_quantity=Decimal("100000"),
        output_item_id=pakki.id,
        output_quantity=Decimal("90000"),
        cost_journal_entry_ids=[expense.id],
    )

    db_session.refresh(batch)
    db_session.refresh(pakki)
    assert batch.input_cost == Decimal("200000.00")
    assert batch.manufacturing_cost == Decimal("10000.00")
    assert batch.total_cost == Decimal("210000.00")
    assert batch.output_unit_cost == Decimal("2.3333")
    assert pakki.average_cost == Decimal("2.33")

    allocation = db_session.scalar(select(BhattaBatchCostAllocation).where(BhattaBatchCostAllocation.bhatta_batch_id == batch.id))
    assert allocation is not None
    assert allocation.journal_entry_id == expense.id
    assert allocation.allocated_amount == Decimal("10000.00")

    with pytest.raises(ValueError, match="already been allocated"):
        complete_bhatta_batch(
            db_session,
            batch_number="B-TEST-002",
            batch_date=date(2026, 9, 3),
            input_item_id=kachi.id,
            input_quantity=Decimal("1"),
            output_item_id=pakki.id,
            output_quantity=Decimal("1"),
            cost_journal_entry_ids=[expense.id],
        )

    # The manufacturing reclassification removes the cost from P&L and the
    # completed cost moves through WIP into inventory.
    wip = account(db_session, "1350")
    wip_lines = db_session.scalars(select(JournalEntryLine).where(JournalEntryLine.account_id == wip.id)).all()
    assert sum((line.debit for line in wip_lines), Decimal("0")) == sum((line.credit for line in wip_lines), Decimal("0"))
