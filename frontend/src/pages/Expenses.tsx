import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { Party } from '../types'
import { money, roleLabel, today } from '../lib/helpers'
import { Field, Modal, Actions, Input, Select, DataTable, Column } from '../components/shared'

const roleOptions = [
  { value: 'customer', label: 'Customer' },
  { value: 'supplier', label: 'Supplier' },
  { value: 'labour', label: 'Labour' },
  { value: 'jamadaar', label: 'Jamadaar' },
  { value: 'general', label: 'General' },
]

export default function Expenses() {
  const [cats, setCats] = useState<{ id: number; name: string }[]>([])
  const [rows, setRows] = useState<any[]>([])
  const [form, setForm] = useState({ category_id: '', party_id: '', amount: '', expense_date: today(), payment_method: 'cash', description: '' })
  const [msg, setMsg] = useState('')

  async function load() {
    try {
      const [c, e] = await Promise.all([api.expenseCategories(), api.expenses()])
      setCats(c)
      setRows(e)
    } catch (e: any) { setMsg(e.message) }
  }

  useEffect(() => { load() }, [])

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    try {
      await api.createExpense({ ...form, category_id: Number(form.category_id), party_id: form.party_id ? Number(form.party_id) : null })
      setMsg('Expense posted successfully.')
      setForm({ ...form, amount: '', description: '', party_id: '' })
      load()
    } catch (e: any) { setMsg(e.message) }
  }

  const expenseCols: Column<any>[] = [
    { key: 'category', header: 'Category', primary: true, render: r => cats.find(c => c.id === r.category_id)?.name || '—' },
    { key: 'date', header: 'Date', render: r => r.expense_date },
    { key: 'method', header: 'Method', render: r => <span className="capitalize">{r.payment_method}</span> },
    { key: 'amount', header: 'Amount', align: 'right', render: r => money(r.amount) },
    { key: 'description', header: 'Description', render: r => r.description || '—' },
  ]

  return (
    <div className="space-y-4">
      <div>
        <span className="eyebrow">OPERATING COSTS</span>
        <h2 className="mt-1 text-2xl font-semibold">Expenses</h2>
        <p className="mt-1 text-xs text-[#6b776f]">Record fuel, electricity, salaries and miscellaneous operating expenses.</p>
      </div>
      <div className="grid gap-4 lg:grid-cols-[420px_1fr]">
        <form onSubmit={submit} className="card p-5 space-y-3">
          <Select label="Category" value={form.category_id} onChange={v => setForm({ ...form, category_id: v })} options={cats.map(c => ({ value: String(c.id), label: c.name }))} />
          <Input label="Amount (PKR)" type="number" value={form.amount} onChange={v => setForm({ ...form, amount: v })} />
          <Input label="Date" type="date" value={form.expense_date} onChange={v => setForm({ ...form, expense_date: v })} />
          <Select label="Payment method" value={form.payment_method} onChange={v => setForm({ ...form, payment_method: v })} options={[{ value: 'cash', label: 'Cash' }, { value: 'bank', label: 'Bank' }]} />
          <Input label="Party / Payee ID (optional)" value={form.party_id} onChange={v => setForm({ ...form, party_id: v })} required={false} />
          <Input label="Description" value={form.description} onChange={v => setForm({ ...form, description: v })} required={false} />
          <button className="btn-primary w-full">Post Expense</button>
          {msg && <p className="text-xs text-[#5c6b61]">{msg}</p>}
        </form>
        <div className="card p-5">
          <span className="eyebrow">EXPENSE LEDGER</span>
          <div className="mt-3">
            <DataTable
              dense
              columns={expenseCols}
              rows={rows}
              rowKey={r => r.id}
              empty="No expenses recorded."
            />
          </div>
        </div>
      </div>
    </div>
  )
}
