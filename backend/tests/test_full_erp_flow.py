"""Full business-flow integration test for the Brick Company ERP.

This intentionally exercises the accounting spine rather than testing isolated
CRUD endpoints.  Run against PostgreSQL for the production-like check.
"""

from datetime import date
from decimal import Decimal

from app.models.accounting import Account, JournalEntry
from app.models.employee import Employee
from app.models.inventory import InventoryItem
from app.models.labour import (
    JamadaarCommissionRate,
    LabourGroup,
    LabourGroupMembership,
    LabourRate,
    LabourRateUnit,
    LabourType,
    LabourPaymentMethod,
    Labourer,
)
from app.models.party import Party, PartyRole
from app.models.payment import PartyPaymentType
from app.models.production import ProductionCircle, ProductionStage, LabourSettlement
from app.schemas import PurchaseCreate, SaleCreate, SaleItemCreate
from app.seeds.chart_of_accounts import seed_chart_of_accounts
from app.services.bhatta_service import complete_bhatta_batch
from app.services.circle_finalization import finalize_production_circle
from app.services.financial_year_service import close_financial_year, create_financial_year
from app.services.inventory_service import receive_stock
from app.services.party_payment_service import record_party_payment
from app.services.payroll_service import process_monthly_payroll
from app.services.production_service import create_production_circle, create_production_record
from app.services.labour_service import record_labour_advance, record_labour_adjustment
from app.api.sales import create_purchase, create_sale


def party(db, name, role="general"):
    p = Party(name=name)
    db.add(p)
    db.flush()
    db.add(PartyRole(party_id=p.id, role=role))
    db.flush()
    return p


def labour(db, p, labour_type, rate):
    l = Labourer(
        party_id=p.id,
        labour_type=labour_type,
        payment_method=LabourPaymentMethod.PER_EINT,
        is_active=True,
    )
    db.add(l)
    db.flush()
    db.add(LabourRate(
        labourer_id=l.id,
        rate=Decimal(rate),
        unit=LabourRateUnit.PER_1000_EINTS,
        effective_from=date(2026, 1, 1),
    ))
    db.flush()
    return l


def test_full_erp_business_flow(db_session):
    seed_chart_of_accounts(db_session)

    financial_year = create_financial_year(
        db_session,
        name="2026",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
    )

    jamadaar = party(db_session, "Jamadaar One", "jamadaar")
    thapaire_party = party(db_session, "Thapaire One", "labour")
    bharai_party = party(db_session, "Bharai One", "labour")
    nakasi_party = party(db_session, "Nakasi One", "labour")
    customer_party = party(db_session, "Brick Customer", "customer")
    supplier_party = party(db_session, "Fuel Supplier", "supplier")
    employee_party = party(db_session, "Office Manager", "employee")

    thapaire = labour(db_session, thapaire_party, LabourType.THAPAIRE, "1000")
    bharai = labour(db_session, bharai_party, LabourType.BHARAI, "500")
    nakasi = labour(db_session, nakasi_party, LabourType.NAKASI, "400")

    group = LabourGroup(
        name="Jamadaar Group",
        jamadaar_id=jamadaar.id,
        start_date=date(2026, 1, 1),
    )
    db_session.add(group)
    db_session.flush()
    db_session.add(LabourGroupMembership(
        group_id=group.id, labourer_id=thapaire.id, start_date=date(2026, 1, 1)
    ))
    db_session.add(JamadaarCommissionRate(
        group_id=group.id, rate=Decimal("2.00"), effective_from=date(2026, 1, 1)
    ))
    db_session.flush()

    # 1) Labour advance + adjustment are immediately recorded in Khata.
    record_labour_advance(
        db_session,
        labourer_id=thapaire.id,
        party_id=thapaire_party.id,
        amount=Decimal("20000"),
        advance_date=date(2026, 8, 5),
        description="Advance",
    )
    record_labour_adjustment(
        db_session,
        labourer_id=thapaire.id,
        party_id=thapaire_party.id,
        amount=Decimal("5000"),
        adjustment_date=date(2026, 8, 20),
        description="Adjustment requested by labourer",
    )

    # 2) One complete production circle.
    circle = create_production_circle(
        db_session,
        circle_number="C-2026-001",
        start_date=date(2026, 8, 1),
    )
    create_production_record(
        db_session,
        circle_id=circle.id,
        labourer_id=thapaire.id,
        production_date=date(2026, 8, 10),
        quantity=Decimal("100000"),
        stage=ProductionStage.THAPAIRE,
    )
    create_production_record(
        db_session,
        circle_id=circle.id,
        labourer_id=bharai.id,
        production_date=date(2026, 8, 15),
        quantity=Decimal("100000"),
        stage=ProductionStage.BHARAI,
    )
    create_production_record(
        db_session,
        circle_id=circle.id,
        labourer_id=nakasi.id,
        production_date=date(2026, 8, 25),
        quantity=Decimal("90000"),
        stage=ProductionStage.NAKASI,
    )

    result = finalize_production_circle(
        db_session,
        circle_id=circle.id,
        settlement_date=date(2026, 8, 31),
    )
    assert result["status"] == "finalized"
    assert result["settlements"] == 3
    assert result["commissions"] == 1

    settlement = db_session.query(LabourSettlement).filter_by(
        production_circle_id=circle.id, labourer_id=thapaire.id
    ).one()
    # 100,000 earning - 20,000 advance = 80,000 payable; the 5,000 adjustment
    # moves part of the advance into the payable side and therefore does not
    # change the final net payable.
    assert settlement.gross_earning == Decimal("100000.00")
    assert settlement.advance_amount == Decimal("20000.00")
    assert settlement.adjustment_amount == Decimal("5000.00")
    assert settlement.net_amount == Decimal("80000.00")

    # 3) Kachi -> Pakki manufacturing stock conversion.
    kachi = InventoryItem(name="Kachi Eint", item_type="kachi", unit="eint")
    pakki = InventoryItem(name="Pakki Eint", item_type="pakki", unit="eint")
    db_session.add_all([kachi, pakki])
    db_session.flush()
    receive_stock(
        db_session,
        item_id=kachi.id,
        quantity=Decimal("100000"),
        unit_cost=Decimal("2.00"),
        movement_date=date(2026, 8, 31),
        reference_type="opening_stock",
        notes="Kachi stock for bhatta",
    )
    complete_bhatta_batch(
        db_session,
        batch_number="B-2026-001",
        batch_date=date(2026, 9, 1),
        input_item_id=kachi.id,
        input_quantity=Decimal("100000"),
        output_item_id=pakki.id,
        output_quantity=Decimal("90000"),
    )
    db_session.refresh(kachi)
    db_session.refresh(pakki)
    assert kachi.current_stock == Decimal("0.00")
    assert pakki.current_stock == Decimal("90000.00")
    assert pakki.average_cost > 0

    # 4) Credit sale creates customer receivable + COGS.
    from app.models.sales import Customer, Supplier
    customer = Customer(party_id=customer_party.id, credit_limit=Decimal("200000"))
    supplier = Supplier(party_id=supplier_party.id, company_name="Fuel Supplier")
    db_session.add_all([customer, supplier])
    db_session.flush()

    sale = create_sale(
        SaleCreate(
            customer_id=customer.id,
            sale_date=date(2026, 9, 2),
            sale_type="credit",
            total_amount=Decimal("90000"),
            paid_amount=Decimal("10000"),
            items=[SaleItemCreate(
                brick_type="Pakki Eint",
                inventory_item_id=pakki.id,
                quantity=Decimal("10000"),
                rate=Decimal("9"),
                amount=Decimal("90000"),
            )],
        ),
        db_session,
    )
    assert sale.total_amount == Decimal("90000.00")

    record_party_payment(
        db_session,
        party_id=customer_party.id,
        payment_type=PartyPaymentType.CUSTOMER_RECEIPT.value,
        amount=Decimal("80000"),
        payment_date=date(2026, 9, 3),
        payment_method="cash",
        description="Customer full settlement",
    )

    # 5) Supplier purchase + later supplier payment.
    clay = InventoryItem(name="Clay", item_type="raw_material", unit="kg")
    db_session.add(clay)
    db_session.flush()
    purchase = create_purchase(
        PurchaseCreate(
            supplier_id=supplier.id,
            inventory_item_id=clay.id,
            purchase_date=date(2026, 9, 4),
            item_description="Clay",
            quantity=Decimal("500"),
            rate=Decimal("200"),
            total_amount=Decimal("100000"),
            paid_amount=Decimal("50000"),
        ),
        db_session,
    )
    assert purchase.total_amount == Decimal("100000.00")
    record_party_payment(
        db_session,
        party_id=supplier_party.id,
        payment_type=PartyPaymentType.SUPPLIER_PAYMENT.value,
        amount=Decimal("50000"),
        payment_date=date(2026, 9, 5),
        payment_method="cash",
        description="Supplier settlement",
    )

    # 6) Monthly salaried employee payroll + payment.
    employee = Employee(
        party_id=employee_party.id,
        designation="Office Manager",
        joining_date=date(2026, 1, 1),
    )
    db_session.add(employee)
    db_session.flush()
    process_monthly_payroll(
        db_session,
        employee_id=employee.id,
        party_id=employee_party.id,
        payroll_month=date(2026, 9, 1),
        salary=Decimal("30000"),
    )
    record_party_payment(
        db_session,
        party_id=employee_party.id,
        payment_type=PartyPaymentType.EMPLOYEE_SALARY.value,
        amount=Decimal("30000"),
        payment_date=date(2026, 9, 30),
        payment_method="cash",
        description="September salary",
    )

    # 7) Miscellaneous expense through the normal accounting layer.
    misc = db_session.query(Account).filter_by(code="5800").one()
    cash = db_session.query(Account).filter_by(code="1100").one()
    from app.services.accounting_service import create_journal_entry
    create_journal_entry(
        db_session,
        entry_date=date(2026, 9, 10),
        description="Miscellaneous expense",
        reference_type="expense",
        lines=[
            {"account_id": misc.id, "debit": Decimal("5000"), "credit": Decimal("0")},
            {"account_id": cash.id, "debit": Decimal("0"), "credit": Decimal("5000")},
        ],
    )

    # 8) Accounting invariant: every posted journal is balanced.
    for entry in db_session.query(JournalEntry).filter(JournalEntry.is_posted.is_(True)).all():
        assert sum((line.debit for line in entry.lines), Decimal("0")) == sum(
            (line.credit for line in entry.lines), Decimal("0")
        )

    # 9) Annual Hisab Kitab closes only after all work is complete.
    closing = close_financial_year(
        db_session,
        financial_year_id=financial_year.id,
    )
    assert closing.total_revenue > 0
    assert closing.total_expenses > 0
    assert closing.net_profit == closing.total_revenue - closing.total_expenses

    # 10) Closed year cannot accept another dated transaction.
    try:
        create_journal_entry(
            db_session,
            entry_date=date(2026, 9, 30),
            description="Must be rejected after annual closing",
            lines=[
                {"account_id": cash.id, "debit": Decimal("1"), "credit": Decimal("0")},
                {"account_id": misc.id, "debit": Decimal("0"), "credit": Decimal("1")},
            ],
        )
    except ValueError as exc:
        assert "closed" in str(exc).lower()
    else:
        raise AssertionError("Closed financial year accepted a new transaction")
