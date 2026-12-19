from datetime import date
from decimal import Decimal

import pytest

from app.models.accounting import JournalEntry
from app.services.accounting_service import (
    create_journal_entry,
    create_labour_advance_entry,
    create_labour_earning_entry,
    create_labour_adjustment_entry,
    create_labour_payment_entry,
    create_jamadaar_commission_entry,
    reverse_journal_entry,
    generate_annual_hisab_kitab,
)
from app.services.account_service import get_system_account
from app.services.labour_service import record_labour_advance


# ── 1. Fundamental accounting rule ──────────────────


def test_balanced_journal_entry(db_session):
    cash = get_system_account(db_session, "1100")
    advance = get_system_account(db_session, "1500")

    entry = create_journal_entry(
        db_session,
        entry_date=date(2026, 8, 31),
        description="Labour advance",
        lines=[
            {
                "account_id": advance.id,
                "debit": Decimal("10000"),
                "credit": Decimal("0"),
            },
            {
                "account_id": cash.id,
                "debit": Decimal("0"),
                "credit": Decimal("10000"),
            },
        ],
    )

    assert entry.id is not None
    assert entry.is_posted is True


# ── 2. Unbalanced entry rejected ────────────────────


def test_unbalanced_journal_entry_is_rejected(db_session):
    cash = get_system_account(db_session, "1100")
    advance = get_system_account(db_session, "1500")

    with pytest.raises(ValueError, match="Unbalanced"):
        create_journal_entry(
            db_session,
            entry_date=date(2026, 8, 31),
            description="Invalid entry",
            lines=[
                {
                    "account_id": advance.id,
                    "debit": Decimal("10000"),
                    "credit": Decimal("0"),
                },
                {
                    "account_id": cash.id,
                    "debit": Decimal("0"),
                    "credit": Decimal("9000"),
                },
            ],
        )


# ── 3. Labour advance accounting ────────────────────


def test_labour_advance_accounting(db_session, labourer, party):
    advance = record_labour_advance(
        db_session,
        labourer_id=labourer.id,
        party_id=party.id,
        amount=Decimal("10000"),
        advance_date=date(2026, 8, 31),
        description="Advance to Ali",
    )

    assert advance.amount == Decimal("10000")

    entry = db_session.query(JournalEntry).filter(
        JournalEntry.reference_type == "labour_advance",
        JournalEntry.reference_id == advance.id,
    ).one()

    assert entry.is_posted is True
    assert len(entry.lines) == 2

    debit_total = sum(line.debit for line in entry.lines)
    credit_total = sum(line.credit for line in entry.lines)

    assert debit_total == Decimal("10000")
    assert credit_total == Decimal("10000")


# ── 4. Partial adjustment ───────────────────────────


def test_partial_labour_adjustment(db_session, party):
    adjustment = create_labour_adjustment_entry(
        db_session,
        party_id=party.id,
        amount=Decimal("15000"),
        adjustment_date=date(2026, 8, 31),
        adjustment_id=100,
        description="Partial advance adjustment",
    )

    assert adjustment.is_posted is True

    assert sum(
        line.debit for line in adjustment.lines
    ) == Decimal("15000")

    assert sum(
        line.credit for line in adjustment.lines
    ) == Decimal("15000")


# ── 5. Thapaire earning ─────────────────────────────


def test_thapaire_earning(db_session, party):
    entry = create_labour_earning_entry(
        db_session,
        labourer_id=1,
        party_id=party.id,
        labour_type="thapaire",
        amount=Decimal("90000"),
        entry_date=date(2026, 8, 31),
        circle_id=10,
    )

    assert entry.is_posted is True

    assert sum(
        line.debit for line in entry.lines
    ) == Decimal("90000")

    assert sum(
        line.credit for line in entry.lines
    ) == Decimal("90000")


# ── 6. All four labour types ────────────────────────


def test_all_labour_types(db_session, party):
    for labour_type in ["thapaire", "bharai", "jalai", "nakasi"]:
        entry = create_labour_earning_entry(
            db_session,
            labourer_id=1,
            party_id=party.id,
            labour_type=labour_type,
            amount=Decimal("50000"),
            entry_date=date(2026, 8, 31),
            circle_id=10,
        )
        assert entry.is_posted is True
        assert sum(line.debit for line in entry.lines) == Decimal("50000")
        assert sum(line.credit for line in entry.lines) == Decimal("50000")


def test_invalid_labour_type(db_session, party):
    with pytest.raises(
        ValueError,
        match="Unsupported labour type",
    ):
        create_labour_earning_entry(
            db_session,
            labourer_id=1,
            party_id=party.id,
            labour_type="unknown",
            amount=Decimal("10000"),
            entry_date=date(2026, 8, 31),
            circle_id=10,
        )


# ── 7. Jamadaar commission ──────────────────────────


def test_jamadaar_commission(db_session, party):
    entry = create_jamadaar_commission_entry(
        db_session,
        jamadaar_party_id=party.id,
        amount=Decimal("4800"),
        entry_date=date(2026, 8, 31),
        commission_id=20,
        circle_id=10,
    )

    assert entry.is_posted is True

    assert sum(
        line.debit for line in entry.lines
    ) == Decimal("4800")

    assert sum(
        line.credit for line in entry.lines
    ) == Decimal("4800")


# ── 8. Reversal entry ────────────────────────────────


def test_reverse_journal_entry(db_session, party):
    advance = get_system_account(db_session, "1500")
    cash = get_system_account(db_session, "1100")

    original = create_journal_entry(
        db_session,
        entry_date=date(2026, 8, 31),
        description="Original advance entry",
        lines=[
            {
                "account_id": advance.id,
                "party_id": party.id,
                "debit": Decimal("10000"),
                "credit": Decimal("0"),
            },
            {
                "account_id": cash.id,
                "debit": Decimal("0"),
                "credit": Decimal("10000"),
            },
        ],
    )

    assert original.is_posted is True
    assert original.is_reversed is False

    reversal = reverse_journal_entry(
        db_session,
        entry_id=original.id,
        reversal_date=date(2026, 9, 1),
        reason="Entry made in error",
    )

    assert reversal.is_posted is True
    assert reversal.id != original.id

    db_session.refresh(original)
    assert original.is_reversed is True
    assert original.reversal_entry_id == reversal.id

    assert reversal.reversed_by_entry_id == original.id
    assert "Reversal of" in reversal.description

    debit_total = sum(line.debit for line in reversal.lines)
    credit_total = sum(line.credit for line in reversal.lines)
    assert debit_total == Decimal("10000")
    assert credit_total == Decimal("10000")

    original_debits = {line.account_id: line.debit for line in original.lines}
    reversal_debits = {line.account_id: line.debit for line in reversal.lines}

    for account_id in original_debits:
        if original_debits[account_id] > 0:
            assert reversal_debits[account_id] == Decimal("0")


def test_cannot_reverse_unposted_entry(db_session, party):
    cash = get_system_account(db_session, "1100")
    advance = get_system_account(db_session, "1500")

    entry = create_journal_entry(
        db_session,
        entry_date=date(2026, 8, 31),
        description="Unposted entry",
        auto_post=False,
        lines=[
            {
                "account_id": advance.id,
                "debit": Decimal("5000"),
                "credit": Decimal("0"),
            },
            {
                "account_id": cash.id,
                "debit": Decimal("0"),
                "credit": Decimal("5000"),
            },
        ],
    )

    with pytest.raises(ValueError, match="unposted"):
        reverse_journal_entry(
            db_session,
            entry_id=entry.id,
            reversal_date=date(2026, 9, 1),
            reason="Test",
        )


def test_cannot_reverse_already_reversed(db_session, party):
    cash = get_system_account(db_session, "1100")
    advance = get_system_account(db_session, "1500")

    original = create_journal_entry(
        db_session,
        entry_date=date(2026, 8, 31),
        description="To reverse",
        lines=[
            {
                "account_id": advance.id,
                "debit": Decimal("5000"),
                "credit": Decimal("0"),
            },
            {
                "account_id": cash.id,
                "debit": Decimal("0"),
                "credit": Decimal("5000"),
            },
        ],
    )

    reverse_journal_entry(
        db_session,
        entry_id=original.id,
        reversal_date=date(2026, 9, 1),
        reason="First reversal",
    )

    with pytest.raises(ValueError, match="already reversed"):
        reverse_journal_entry(
            db_session,
            entry_id=original.id,
            reversal_date=date(2026, 9, 2),
            reason="Second reversal attempt",
        )


# ── 9. Annual Hisab Kitab ────────────────────────────


def test_annual_hisab_kitab(db_session, party):
    cash = get_system_account(db_session, "1100")
    advance = get_system_account(db_session, "1500")

    create_journal_entry(
        db_session,
        entry_date=date(2026, 3, 15),
        description="Advance in March",
        lines=[
            {
                "account_id": advance.id,
                "party_id": party.id,
                "debit": Decimal("20000"),
                "credit": Decimal("0"),
            },
            {
                "account_id": cash.id,
                "debit": Decimal("0"),
                "credit": Decimal("20000"),
            },
        ],
    )

    create_journal_entry(
        db_session,
        entry_date=date(2026, 6, 20),
        description="Payment in June",
        lines=[
            {
                "account_id": advance.id,
                "party_id": party.id,
                "debit": Decimal("0"),
                "credit": Decimal("5000"),
            },
            {
                "account_id": cash.id,
                "debit": Decimal("5000"),
                "credit": Decimal("0"),
            },
        ],
    )

    result = generate_annual_hisab_kitab(
        db_session,
        party_id=party.id,
        year=2026,
    )

    assert result["party_id"] == party.id
    assert result["party_name"] == party.name
    assert result["year"] == 2026
    assert result["total_naam"] == Decimal("20000")
    assert result["total_jama"] == Decimal("5000")
    assert result["closing_balance"] == Decimal("15000")
    assert result["entry_count"] == 2


def test_annual_hisab_kitab_with_opening_balance(db_session, party):
    cash = get_system_account(db_session, "1100")
    advance = get_system_account(db_session, "1500")

    create_journal_entry(
        db_session,
        entry_date=date(2025, 11, 10),
        description="Old year advance",
        lines=[
            {
                "account_id": advance.id,
                "party_id": party.id,
                "debit": Decimal("30000"),
                "credit": Decimal("0"),
            },
            {
                "account_id": cash.id,
                "debit": Decimal("0"),
                "credit": Decimal("30000"),
            },
        ],
    )

    create_journal_entry(
        db_session,
        entry_date=date(2026, 4, 5),
        description="Current year payment",
        lines=[
            {
                "account_id": advance.id,
                "party_id": party.id,
                "debit": Decimal("0"),
                "credit": Decimal("10000"),
            },
            {
                "account_id": cash.id,
                "debit": Decimal("10000"),
                "credit": Decimal("0"),
            },
        ],
    )

    result = generate_annual_hisab_kitab(
        db_session,
        party_id=party.id,
        year=2026,
    )

    assert result["opening_balance"] == Decimal("30000")
    assert result["total_naam"] == Decimal("0")
    assert result["total_jama"] == Decimal("10000")
    assert result["closing_balance"] == Decimal("20000")
    assert result["entry_count"] == 1
