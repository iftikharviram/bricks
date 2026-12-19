from datetime import date
from decimal import Decimal

import pytest

from app.models.party import Party, PartyRole
from app.models.labour import (
    LabourAdvance,
    LabourAdjustment,
    LabourGroup,
    LabourGroupMembership,
    LabourRate,
    Labourer,
    LabourType,
    LabourPaymentMethod,
    LabourRateUnit,
)
from app.models.production import (
    ProductionCircle,
    ProductionRecord,
    ProductionStage,
    LabourSettlement,
)
from app.models.accounting import Account, JournalEntry, JournalEntryLine
from app.seeds.chart_of_accounts import seed_chart_of_accounts
from app.services.accounting_service import create_labour_advance_entry
from app.services.labour_service import record_labour_advance
from app.services.production_service import create_production_circle, create_production_record
from app.services.circle_finalization import finalize_production_circle


def setup_test_data(db):
    seed_chart_of_accounts(db)

    jamadaar_party = Party(name="Jamadaar Ahmed", phone="0300-1111111")
    db.add(jamadaar_party)
    db.flush()

    role = PartyRole(party_id=jamadaar_party.id, role="jamadaar")
    db.add(role)
    db.flush()

    ali_party = Party(name="Ali", phone="0300-2222222")
    db.add(ali_party)
    db.flush()
    role2 = PartyRole(party_id=ali_party.id, role="labour")
    db.add(role2)
    db.flush()

    bilal_party = Party(name="Bilal", phone="0300-3333333")
    db.add(bilal_party)
    db.flush()
    role3 = PartyRole(party_id=bilal_party.id, role="labour")
    db.add(role3)
    db.flush()

    ali_labourer = Labourer(
        party_id=ali_party.id,
        labour_type=LabourType.THAPAIRE,
        payment_method=LabourPaymentMethod.PER_EINT,
    )
    db.add(ali_labourer)
    db.flush()

    bilal_labourer = Labourer(
        party_id=bilal_party.id,
        labour_type=LabourType.THAPAIRE,
        payment_method=LabourPaymentMethod.PER_EINT,
    )
    db.add(bilal_labourer)
    db.flush()

    ali_rate = LabourRate(
        labourer_id=ali_labourer.id,
        rate=Decimal("900"),
        unit=LabourRateUnit.PER_1000_EINTS,
        effective_from=date(2026, 1, 1),
    )
    db.add(ali_rate)

    bilal_rate = LabourRate(
        labourer_id=bilal_labourer.id,
        rate=Decimal("850"),
        unit=LabourRateUnit.PER_1000_EINTS,
        effective_from=date(2026, 1, 1),
    )
    db.add(bilal_rate)

    group = LabourGroup(
        name="Jamadaar Ahmed Group",
        jamadaar_id=jamadaar_party.id,
        start_date=date(2026, 1, 1),
    )
    db.add(group)
    db.flush()

    from app.models.labour import JamadaarCommissionRate

    membership1 = LabourGroupMembership(
        group_id=group.id,
        labourer_id=ali_labourer.id,
        start_date=date(2026, 1, 1),
    )
    db.add(membership1)

    membership2 = LabourGroupMembership(
        group_id=group.id,
        labourer_id=bilal_labourer.id,
        start_date=date(2026, 1, 1),
    )
    db.add(membership2)

    commission_rate = JamadaarCommissionRate(
        group_id=group.id,
        rate=Decimal("2.00"),
        effective_from=date(2026, 1, 1),
    )
    db.add(commission_rate)

    db.flush()

    return {
        "ali_party": ali_party,
        "bilal_party": bilal_party,
        "jamadaar_party": jamadaar_party,
        "ali_labourer": ali_labourer,
        "bilal_labourer": bilal_labourer,
        "group": group,
    }


def test_complete_circle_flow(db_session):
    data = setup_test_data(db_session)

    circle = create_production_circle(
        db_session,
        circle_number="CIRCLE-001",
        start_date=date(2026, 8, 1),
    )

    advance1 = record_labour_advance(
        db_session,
        labourer_id=data["ali_labourer"].id,
        party_id=data["ali_party"].id,
        amount=Decimal("10000"),
        advance_date=date(2026, 8, 5),
        description="Advance to Ali",
    )

    advance2 = record_labour_advance(
        db_session,
        labourer_id=data["ali_labourer"].id,
        party_id=data["ali_party"].id,
        amount=Decimal("5000"),
        advance_date=date(2026, 8, 15),
        description="Second advance to Ali",
    )

    record1 = create_production_record(
        db_session,
        circle_id=circle.id,
        labourer_id=data["ali_labourer"].id,
        production_date=date(2026, 8, 10),
        quantity=Decimal("50000"),
        stage=ProductionStage.THAPAIRE,
    )

    record2 = create_production_record(
        db_session,
        circle_id=circle.id,
        labourer_id=data["ali_labourer"].id,
        production_date=date(2026, 8, 20),
        quantity=Decimal("50000"),
        stage=ProductionStage.THAPAIRE,
    )

    record3 = create_production_record(
        db_session,
        circle_id=circle.id,
        labourer_id=data["bilal_labourer"].id,
        production_date=date(2026, 8, 15),
        quantity=Decimal("80000"),
        stage=ProductionStage.THAPAIRE,
    )

    assert record1.amount == Decimal("45000")
    assert record2.amount == Decimal("45000")
    assert record3.amount == Decimal("68000")

    result = finalize_production_circle(
        db_session,
        circle_id=circle.id,
        settlement_date=date(2026, 8, 31),
    )

    assert result["status"] == "finalized"
    assert result["settlements"] == 2
    assert result["commissions"] >= 1

    settlements = db_session.query(LabourSettlement).filter(
        LabourSettlement.production_circle_id == circle.id
    ).all()

    assert len(settlements) == 2

    ali_settlement = next(
        s for s in settlements if s.labourer_id == data["ali_labourer"].id
    )

    assert ali_settlement.gross_earning == Decimal("90000")
    assert ali_settlement.advance_amount == Decimal("15000")
    assert ali_settlement.adjustment_amount == Decimal("0.00")
    assert ali_settlement.net_amount == Decimal("75000.00")
    assert ali_settlement.status == "finalized"

    entries = db_session.query(JournalEntry).filter(
        JournalEntry.reference_type == "production_circle",
        JournalEntry.reference_id == circle.id,
    ).all()

    assert len(entries) >= 2

    for entry in entries:
        assert entry.is_posted is True
        total_debit = sum(line.debit for line in entry.lines)
        total_credit = sum(line.credit for line in entry.lines)
        assert total_debit == total_credit

    advance_entries = db_session.query(JournalEntry).filter(
        JournalEntry.reference_type == "labour_advance",
    ).all()

    assert len(advance_entries) == 2

    circle_final = db_session.get(ProductionCircle, circle.id)
    assert circle_final.status == "completed"

    print()
    print("=" * 60)
    print("COMPLETE CIRCLE FLOW TEST PASSED")
    print("=" * 60)
    print(f"Circle: {circle.circle_number}")
    print(f"Ali earning: Rs.{ali_settlement.gross_earning}")
    print(f"Ali advance: Rs.{ali_settlement.advance_amount}")
    print(f"Ali net: Rs.{ali_settlement.net_amount}")
    print(f"Bilal earning: Rs.{next(s for s in settlements if s.labourer_id == data['bilal_labourer'].id).gross_earning}")
    print(f"Total journal entries: {db_session.query(JournalEntry).count()}")
    print(f"Circle status: {circle_final.status}")
    print("=" * 60)


def test_financial_year_creation_and_closing(db_session):
    from app.models.financial_year import FinancialYear, FinancialYearStatus, AnnualClosing
    from app.services.financial_year_service import create_financial_year, close_financial_year

    year = create_financial_year(
        db_session,
        name="2025-26",
        start_date=date(2025, 7, 1),
        end_date=date(2026, 6, 30),
    )

    cash = db_session.query(Account).filter_by(code="1100").one()
    sales = db_session.query(Account).filter_by(code="4100").one()
    expenses = db_session.query(Account).filter_by(code="5800").one()

    sale = JournalEntry(
        entry_number="FY-TEST-001",
        entry_date=date(2025, 8, 1),
        description="Test sale",
        is_posted=True,
    )
    db_session.add(sale)
    db_session.flush()
    db_session.add_all([
        JournalEntryLine(journal_entry_id=sale.id, account_id=cash.id, debit=Decimal("100000"), credit=Decimal("0")),
        JournalEntryLine(journal_entry_id=sale.id, account_id=sales.id, debit=Decimal("0"), credit=Decimal("100000")),
    ])

    expense = JournalEntry(
        entry_number="FY-TEST-002",
        entry_date=date(2025, 8, 2),
        description="Test expense",
        is_posted=True,
    )
    db_session.add(expense)
    db_session.flush()
    db_session.add_all([
        JournalEntryLine(journal_entry_id=expense.id, account_id=expenses.id, debit=Decimal("30000"), credit=Decimal("0")),
        JournalEntryLine(journal_entry_id=expense.id, account_id=cash.id, debit=Decimal("0"), credit=Decimal("30000")),
    ])
    db_session.flush()

    closing = close_financial_year(db_session, financial_year_id=year.id)

    assert closing.total_revenue == Decimal("100000")
    assert closing.total_expenses == Decimal("30000")
    assert closing.net_profit == Decimal("70000")
    assert closing.cash_balance == Decimal("70000")
    assert year.status == FinancialYearStatus.CLOSED.value
    assert db_session.query(AnnualClosing).filter_by(financial_year_id=year.id).count() == 1
