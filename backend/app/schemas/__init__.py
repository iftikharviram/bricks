from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict


# ── Party Schemas ────────────────────────────────────


class PartyCreate(BaseModel):
    name: str
    phone: str | None = None
    address: str | None = None


class PartyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    phone: str | None
    address: str | None
    is_active: bool
    created_at: datetime


class PartyRoleCreate(BaseModel):
    role: str


class PartyRoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    party_id: int
    role: str


# ── Labourer Schemas ─────────────────────────────────


class LabourerCreate(BaseModel):
    party_id: int
    labour_type: str
    payment_method: str
    joining_date: date | None = None


class LabourerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    party_id: int
    labour_type: str
    payment_method: str
    joining_date: date | None
    is_active: bool


class LabourRateCreate(BaseModel):
    labourer_id: int
    rate: Decimal
    unit: str
    effective_from: date
    effective_to: date | None = None


class LabourRateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    labourer_id: int
    rate: Decimal
    unit: str
    effective_from: date
    effective_to: date | None


# ── Labour Group Schemas ─────────────────────────────


class LabourGroupCreate(BaseModel):
    name: str
    jamadaar_id: int
    start_date: date
    end_date: date | None = None


class LabourGroupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    jamadaar_id: int
    start_date: date
    end_date: date | None
    is_active: bool


class GroupMembershipCreate(BaseModel):
    labourer_id: int
    start_date: date
    end_date: date | None = None


class CommissionRateCreate(BaseModel):
    rate: Decimal
    effective_from: date
    effective_to: date | None = None


class CommissionRateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    group_id: int
    rate: Decimal
    effective_from: date
    effective_to: date | None


# ── Labour Payment Schemas ────────────────────────────


class LabourPaymentCreate(BaseModel):
    labourer_id: int
    party_id: int
    settlement_id: int | None = None
    amount: Decimal
    payment_date: date
    payment_method: str
    description: str | None = None


class LabourPaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    labourer_id: int
    party_id: int
    settlement_id: int | None
    amount: Decimal
    payment_date: date
    payment_method: str
    description: str | None


# ── Sales Schemas ─────────────────────────────────────


class CustomerCreate(BaseModel):
    party_id: int
    credit_limit: Decimal = Decimal("0")


class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    party_id: int
    credit_limit: Decimal
    is_active: bool


class SaleItemCreate(BaseModel):
    brick_type: str
    inventory_item_id: int | None = None
    quantity: Decimal
    rate: Decimal
    amount: Decimal


class SaleCreate(BaseModel):
    customer_id: int
    sale_date: date
    sale_type: str = "cash"
    total_amount: Decimal
    paid_amount: Decimal = Decimal("0")
    notes: str | None = None
    items: list[SaleItemCreate] = []


class SaleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    sale_date: date
    sale_type: str
    total_amount: Decimal
    paid_amount: Decimal
    notes: str | None


class SupplierCreate(BaseModel):
    party_id: int
    company_name: str | None = None


class SupplierResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    party_id: int
    company_name: str | None
    is_active: bool


class PurchaseCreate(BaseModel):
    supplier_id: int
    inventory_item_id: int | None = None
    purchase_date: date
    item_description: str
    quantity: Decimal
    rate: Decimal
    total_amount: Decimal
    paid_amount: Decimal = Decimal("0")
    notes: str | None = None


class PurchaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    supplier_id: int
    purchase_date: date
    item_description: str
    quantity: Decimal
    rate: Decimal
    total_amount: Decimal
    paid_amount: Decimal
    notes: str | None


# ── Inventory Schemas ─────────────────────────────────


class InventoryItemCreate(BaseModel):
    name: str
    item_type: str
    unit: str


class InventoryItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    item_type: str
    unit: str
    current_stock: Decimal
    average_cost: Decimal
    is_active: bool


class StockMovementCreate(BaseModel):
    inventory_item_id: int
    movement_date: date
    movement_type: str
    quantity: Decimal
    unit_cost: Decimal = Decimal("0")
    reference_type: str | None = None
    reference_id: int | None = None
    notes: str | None = None


class StockMovementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    inventory_item_id: int
    movement_date: date
    movement_type: str
    quantity: Decimal
    reference_type: str | None
    reference_id: int | None
    unit_cost: Decimal
    total_cost: Decimal


# ── Labour Advance Schemas ───────────────────────────


class LabourAdvanceCreate(BaseModel):
    labourer_id: int
    party_id: int
    amount: Decimal
    advance_date: date
    description: str | None = None


class LabourAdvanceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    labourer_id: int
    amount: Decimal
    advance_date: date
    description: str | None


# ── Labour Adjustment Schemas ────────────────────────


class LabourAdjustmentCreate(BaseModel):
    labourer_id: int
    party_id: int
    amount: Decimal
    adjustment_date: date
    description: str | None = None


class LabourAdjustmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    labourer_id: int
    amount: Decimal
    adjustment_date: date
    description: str | None


# ── Production Circle Schemas ────────────────────────


class ProductionCircleCreate(BaseModel):
    circle_number: str
    start_date: date
    notes: str | None = None


class ProductionCircleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    circle_number: str
    start_date: date
    end_date: date | None
    status: str
    notes: str | None
    created_at: datetime
    completed_at: datetime | None


# ── Production Record Schemas ────────────────────────


class ProductionRecordCreate(BaseModel):
    labourer_id: int
    production_date: date
    quantity: Decimal
    stage: str
    notes: str | None = None


class ProductionRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    production_circle_id: int
    labourer_id: int
    stage: str
    production_date: date
    quantity: Decimal
    rate: Decimal
    amount: Decimal
    notes: str | None


# ── Settlement Schemas ───────────────────────────────


class LabourSettlementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    production_circle_id: int
    labourer_id: int
    opening_balance: Decimal
    gross_earning: Decimal
    advance_amount: Decimal
    adjustment_amount: Decimal
    commission_amount: Decimal
    payment_amount: Decimal
    net_amount: Decimal
    closing_balance: Decimal
    status: str
    settlement_date: date | None


class LabourKhataEntryResponse(BaseModel):
    date: date
    entry_number: str
    detail: str
    reference_type: str | None
    reference_id: int | None
    naam: Decimal
    jama: Decimal
    baaqi: Decimal
    balance_side: str


class LabourKhataResponse(BaseModel):
    labourer_id: int
    party_id: int
    labourer_name: str
    start_date: date | None
    end_date: date | None
    opening_balance: Decimal
    total_naam: Decimal
    total_jama: Decimal
    closing_balance: Decimal
    balance_side: str
    entries: list[LabourKhataEntryResponse]


# ── Expense Schemas ──────────────────────────────────


class ExpenseCategoryCreate(BaseModel):
    name: str
    description: str | None = None
    expense_account_id: int


class ExpenseCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    expense_account_id: int
    is_active: bool


class ExpenseCreate(BaseModel):
    expense_date: date
    category_id: int
    party_id: int | None = None
    amount: Decimal
    payment_method: str
    description: str | None = None


class ExpenseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    expense_date: date
    category_id: int
    party_id: int | None
    amount: Decimal
    payment_method: str
    description: str | None


# ── Employee Schemas ─────────────────────────────────


class EmployeeCreate(BaseModel):
    party_id: int
    designation: str
    joining_date: date | None = None


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    party_id: int
    designation: str
    joining_date: date | None
    is_active: bool


# ── Journal Entry Schemas ────────────────────────────


class JournalLineCreate(BaseModel):
    account_id: int
    party_id: int | None = None
    description: str | None = None
    debit: Decimal = Decimal("0")
    credit: Decimal = Decimal("0")


class JournalEntryCreate(BaseModel):
    entry_date: date
    description: str
    lines: list[JournalLineCreate]
    reference_type: str | None = None
    reference_id: int | None = None


class ReversalCreate(BaseModel):
    reversal_date: date
    reason: str


class AnnualHisabKitabResponse(BaseModel):
    party_id: int
    party_name: str
    year: int
    opening_balance: Decimal
    total_naam: Decimal
    total_jama: Decimal
    closing_balance: Decimal
    entry_count: int
    summary_by_type: list[dict]
    entries: list[dict]


class JournalLineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    account_id: int
    party_id: int | None
    description: str | None
    debit: Decimal
    credit: Decimal


class JournalEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    entry_number: str
    entry_date: date
    description: str
    reference_type: str | None
    reference_id: int | None
    is_posted: bool
    posted_at: datetime | None
    is_reversed: bool
    reversed_by_entry_id: int | None
    reversal_entry_id: int | None
    lines: list[JournalLineResponse] = []


# ── Report Schemas ───────────────────────────────────


class KhataEntry(BaseModel):
    date: date
    description: str
    naam: Decimal = Decimal("0")
    jama: Decimal = Decimal("0")
    baaqi: Decimal = Decimal("0")


class KhataReport(BaseModel):
    party_id: int
    party_name: str
    entries: list[KhataEntry]
    closing_balance: Decimal


class RoznamchaEntry(BaseModel):
    date: date
    entry_number: str
    description: str
    debit: Decimal
    credit: Decimal


class CashBookSummary(BaseModel):
    opening_balance: Decimal
    total_receipts: Decimal
    total_payments: Decimal
    closing_balance: Decimal
    entries: list[RoznamchaEntry]

# ── Financial Year / Annual Hisab Kitab Schemas ─────

class FinancialYearCreate(BaseModel):
    name: str
    start_date: date
    end_date: date


class FinancialYearResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    start_date: date
    end_date: date
    status: str
    closed_at: datetime | None


class AnnualClosingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    financial_year_id: int
    total_revenue: Decimal
    total_expenses: Decimal
    net_profit: Decimal
    cash_balance: Decimal
    created_at: datetime
