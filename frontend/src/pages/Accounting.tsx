import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { RoznamchaEntry, CashBookResult } from '../types'
import { money, today } from '../lib/helpers'
import { Header, Metric, DataTable, Column } from '../components/shared'

const rozCols: Column<RoznamchaEntry>[] = [
  { key: 'date', header: 'Date', render: r => r.entry_date },
  { key: 'voucher', header: 'Voucher', render: r => r.entry_number },
  { key: 'detail', header: 'Detail', primary: true, render: r => r.description },
  { key: 'debit', header: 'Naam / Debit', align: 'right', render: r => Number(r.debit) ? money(r.debit) : '—' },
  { key: 'credit', header: 'Jama / Credit', align: 'right', render: r => Number(r.credit) ? money(r.credit) : '—' },
]

export default function Accounting() {
  const [tab, setTab] = useState<'roznamcha' | 'cash'>('roznamcha')
  const [rows, setRows] = useState<RoznamchaEntry[]>([])
  const [tot, setTot] = useState<CashBookResult | null>(null)
  const [from, setFrom] = useState('')
  const [to, setTo] = useState(today())
  const [msg, setMsg] = useState('')

  async function run() {
    try {
      setMsg('')
      if (tab === 'cash') {
        const d: CashBookResult = await api.cashBook(from, to)
        setRows(d.entries || [])
        setTot(d)
      } else {
        const d = await api.roznamcha(from, to)
        setRows(d.entries || d || [])
        setTot(null)
      }
    } catch (e: any) { setMsg(e.message) }
  }

  useEffect(() => { run() }, [tab])

  return (
    <div className="space-y-4">
      <Header eyebrow="ACCOUNTING" title="Roznamcha & Cash Book" text="One journal drives the operational accounting views." />
      <div className="card flex flex-col items-stretch gap-3 p-4 sm:flex-row sm:flex-wrap sm:items-end">
        <label className="text-xs font-medium">
          View
          <select className="input" value={tab} onChange={e => setTab(e.target.value as any)}>
            <option value="roznamcha">Roznamcha</option>
            <option value="cash">Cash Book</option>
          </select>
        </label>
        <label className="text-xs font-medium">
          From
          <input className="input" type="date" value={from} onChange={e => setFrom(e.target.value)} />
        </label>
        <label className="text-xs font-medium">
          To
          <input className="input" type="date" value={to} onChange={e => setTo(e.target.value)} />
        </label>
        <button className="btn-primary" onClick={run}>Refresh</button>
      </div>
      {msg && <p className="text-xs text-[#6b776f]">{msg}</p>}
      {tot && (
        <div className="grid gap-3 md:grid-cols-3">
          <Metric label="Receipts" value={tot.total_receipts} />
          <Metric label="Payments" value={tot.total_payments} />
          <Metric label="Closing Cash" value={tot.closing_balance} />
        </div>
      )}
      <div className="card p-5">
        <DataTable
          columns={rozCols}
          rows={rows}
          rowKey={r => r.id}
          minWidth={640}
          dense
          empty="No entries found."
        />
      </div>
    </div>
  )
}
