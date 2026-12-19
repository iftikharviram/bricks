import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { Party, Payment } from '../types'
import { money, today } from '../lib/helpers'
import { Header, Input, Select, DataTable, Column } from '../components/shared'

const paymentTypes = [
  { value: 'customer_receipt', label: 'Customer Receipt' },
  { value: 'supplier_payment', label: 'Supplier Payment' },
  { value: 'jamadaar_payment', label: 'Jamadaar Payment' },
  { value: 'employee_salary', label: 'Employee Salary' },
]

const methods = [
  { value: 'cash', label: 'Cash' },
  { value: 'bank', label: 'Bank' },
]

export default function Payments() {
  const [parties, setParties] = useState<Party[]>([])
  const [rows, setRows] = useState<Payment[]>([])
  const [form, setForm] = useState({ party_id: '', payment_type: 'customer_receipt', amount: '', payment_date: today(), payment_method: 'cash', description: '' })
  const [msg, setMsg] = useState('')

  async function load() {
    try {
      setParties(await api.parties())
      setRows(await api.payments())
    } catch (e: any) { setMsg(e.message) }
  }

  useEffect(() => { load() }, [])

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    try {
      await api.createPayment({ ...form, party_id: Number(form.party_id) })
      setMsg('Payment recorded successfully.')
      setForm({ ...form, amount: '', description: '' })
      load()
    } catch (e: any) { setMsg(e.message) }
  }

  const partyName = (id: number) => parties.find(p => p.id === id)?.name || `Party #${id}`

  const paymentCols: Column<Payment>[] = [
    { key: 'party', header: 'Party', primary: true, render: r => partyName(r.party_id) },
    { key: 'date', header: 'Date', render: r => r.payment_date },
    { key: 'type', header: 'Type', render: r => <span className="capitalize">{r.payment_type?.replace(/_/g, ' ')}</span> },
    { key: 'method', header: 'Method', render: r => <span className="capitalize">{r.payment_method}</span> },
    { key: 'amount', header: 'Amount', align: 'right', render: r => money(r.amount) },
  ]

  return (
    <div className="space-y-4">
      <Header eyebrow="CASH & BANK" title="Payments & Receipts" text="Record customer receipts, supplier payments, Jamadaar payments and salaries." />
      <div className="grid gap-4 lg:grid-cols-[420px_1fr]">
        <form onSubmit={submit} className="card p-5 space-y-3">
          <Select label="Party" value={form.party_id} onChange={v => setForm({ ...form, party_id: v })} options={parties.map(x => ({ value: String(x.id), label: x.name }))} />
          <Select label="Type" value={form.payment_type} onChange={v => setForm({ ...form, payment_type: v })} options={paymentTypes} />
          <Input label="Amount (PKR)" type="number" value={form.amount} onChange={v => setForm({ ...form, amount: v })} />
          <Input label="Date" type="date" value={form.payment_date} onChange={v => setForm({ ...form, payment_date: v })} />
          <Select label="Method" value={form.payment_method} onChange={v => setForm({ ...form, payment_method: v })} options={methods} />
          <Input label="Description" value={form.description} onChange={v => setForm({ ...form, description: v })} required={false} />
          <button className="btn-primary w-full">Record Payment</button>
          {msg && <p className="text-xs text-[#5c6b61]">{msg}</p>}
        </form>

        <div className="card p-5">
          <span className="eyebrow">PAYMENT HISTORY</span>
          <div className="mt-3">
            <DataTable
              dense
              columns={paymentCols}
              rows={rows}
              rowKey={r => r.id}
              empty="No payments recorded."
            />
          </div>
        </div>
      </div>
    </div>
  )
}
