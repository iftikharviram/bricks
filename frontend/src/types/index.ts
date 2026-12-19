export type Me = { id: number; username: string; full_name: string; tenant_id: number; role: string; is_platform_admin?: boolean }

export type PlatformTenant = {
  id: number; name: string; slug: string; is_active: boolean
  subscription_status: string | null; monthly_fee: string; currency: string
  next_billing_date: string | null; billing_model: string
}
export type PermissionState = { role: string | null; permissions: string[] }
export type Dashboard = {
  company: { id: number; name: string; slug: string } | null
  counts: { parties: number; labourers: number; employees: number; inventory_items: number; open_production_circles: number }
  today: { sales: string; expenses: string; net_cash_activity: string }
  features: string; billing_model: string
}

export type Party = { id: number; name: string; phone: string | null; address: string | null; is_active: boolean; created_at: string; roles: string[] }
export type PartyMinimal = { id: number; name: string; phone: string | null; roles: string[] }

export type KhataEntry = { date: string; description: string; naam: string; jama: string; baaqi: string }
export type Khata = { party_id: number; party_name: string; entries: KhataEntry[]; closing_balance: string }

export type Labourer = { id: number; party_id: number; labour_type: string; payment_method: string; joining_date: string | null; is_active: boolean }
export type LabourBalance = { advance_balance: string; payable_balance: string; net_payable: string; balance_side: string }
export type LabourKhataEntry = { date: string; entry_number: string; detail: string; naam: string; jama: string; baaqi: string; balance_side: string }
export type LabourKhata = {
  labourer_id: number; party_id: number; labourer_name: string; opening_balance: string;
  total_naam: string; total_jama: string; closing_balance: string; balance_side: string; entries: LabourKhataEntry[]
}

export type ProductionCircle = { id: number; circle_number: string; start_date: string; end_date: string | null; status: string; notes: string | null }
export type ProductionRecord = { id: number; production_circle_id: number; labourer_id: number; stage: string; production_date: string; quantity: string; rate: string; amount: string; notes: string | null }
export type ProductionSettlement = { id: number; labourer_id: number; gross_earning: string; advance_amount: string; adjustment_amount: string; commission_amount: string; payment_amount: string; net_amount: string; closing_balance: string; status: string }

export type InventoryItem = { id: number; name: string; item_type: string; unit: string; current_stock: string; average_cost: string; is_active: boolean }
export type InventoryMovement = { id: number; inventory_item_id: number; movement_date: string; movement_type: string; quantity: string; unit_cost: string; total_cost: string; reference_type: string | null; reference_id: number | null; notes: string | null }

export type BhattaBatch = { id: number; batch_number: string; batch_date: string; input_item_id: number; input_quantity: string; output_item_id: number; output_quantity: string; wastage_quantity: string; status: string; notes: string | null; production_circle_id: number | null; input_cost: string; manufacturing_cost: string; total_cost: string; output_unit_cost: string }
export type BhattaCost = { journal_entry_id: number; entry_number: string; entry_date: string; description: string; account_code: string; cost_category: string; amount: string }

export type Customer = { id: number; party_id: number; name: string; phone: string | null; credit_limit: string }
export type Supplier = { id: number; party_id: number; name: string; phone: string | null; company_name: string | null }
export type Sale = { id: number; customer_id: number; sale_date: string; sale_type: string; total_amount: string; paid_amount: string; notes: string | null }
export type Purchase = { id: number; supplier_id: number; purchase_date: string; item_description: string; quantity: string; rate: string; total_amount: string; paid_amount: string; notes: string | null }

export type Employee = { id: number; party_id: number; designation: string; joining_date: string | null; is_active: boolean }
export type PayrollRecord = { id: number; employee_id: number; payroll_month: string; salary: string; description: string | null; created_at: string }

export type Payment = { id: number; party_id: number; payment_type: string; amount: string; payment_date: string; payment_method: string; description: string | null; created_at: string }
export type Expense = { id: number; category_id: number; party_id: number | null; amount: string; expense_date: string; payment_method: string; description: string | null; created_at: string }
export type ExpenseCategory = { id: number; name: string }

export type FinancialYear = { id: number; name: string; start_date: string; end_date: string; status: string }

export type Account = { id: number; code: string; name: string; account_type: string }

export type JournalEntry = { id: number; entry_number: string; entry_date: string; description: string; debit: string; credit: string }

export type TrialBalanceEntry = { account_code: string; account_name: string; debit: string; credit: string }
export type TrialBalance = { entries: TrialBalanceEntry[]; total_debit: string; total_credit: string; is_balanced: boolean }
export type ProfitLoss = { total_revenue: string; total_expenses: string; net_profit: string; revenue: { account_name: string; amount: string }[]; expenses: { account_name: string; amount: string }[] }
export type BalanceSheet = { total_assets: string; total_liabilities: string; total_equity: string; assets: { account_name: string; amount: string }[]; liabilities: { account_name: string; amount: string }[]; equity: { account_name: string; amount: string }[] }
export type GeneralLedgerEntry = { id: number; entry_date: string; entry_number: string; description: string; debit: string; credit: string; balance: string }

export type Company = { id: number; name: string; slug: string }
export type User = { membership_id: number; user_id: number; username: string; full_name: string; role: string; is_active: boolean }
export type Role = { id: number; name: string; is_system: boolean; permissions: string[] }
export type AuditLog = { id: number; action: string; entity_type: string; entity_id: number | null; details: string | null; created_at: string }

export type RoznamchaEntry = { id: number; entry_date: string; entry_number: string; description: string; debit: string; credit: string }
export type CashBookResult = { entries: RoznamchaEntry[]; total_receipts: string; total_payments: string; closing_balance: string }
