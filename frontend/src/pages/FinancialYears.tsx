import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { FinancialYear } from '../types'
import { Header, Input } from '../components/shared'

export default function FinancialYears() {
  const [years, setYears] = useState<FinancialYear[]>([])
  const [form, setForm] = useState({ name: '', start_date: '', end_date: '' })
  const [msg, setMsg] = useState('')

  async function load() {
    try { setYears(await api.financialYears()) } catch (e: any) { setMsg(e.message) }
  }

  useEffect(() => { load() }, [])

  async function create(e: React.FormEvent) {
    e.preventDefault()
    try {
      await api.createFinancialYear(form)
      setMsg('Financial year created.')
      setForm({ name: '', start_date: '', end_date: '' })
      load()
    } catch (e: any) { setMsg(e.message) }
  }

  async function close(id: number) {
    if (!confirm('Close this financial year? This cannot be undone from the normal workflow.')) return
    try {
      await api.closeFinancialYear(id)
      setMsg('Financial year closed and annual Hisab Kitab saved.')
      load()
    } catch (e: any) { setMsg(e.message) }
  }

  return (
    <div className="space-y-4">
      <Header eyebrow="YEAR END" title="Financial Years" text="Create and safely close accounting years without changing historical transactions." />
      <div className="grid gap-4 lg:grid-cols-[420px_1fr]">
        <form onSubmit={create} className="card p-5 space-y-3">
          <Input label="Year name" value={form.name} onChange={v => setForm({ ...form, name: v })} />
          <Input label="Start date" type="date" value={form.start_date} onChange={v => setForm({ ...form, start_date: v })} />
          <Input label="End date" type="date" value={form.end_date} onChange={v => setForm({ ...form, end_date: v })} />
          <button className="btn-primary w-full">Create Financial Year</button>
          {msg && <p className="text-xs text-[#5c6b61]">{msg}</p>}
        </form>

        <div className="space-y-2">
          {years.map(y => (
            <div className="card flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between" key={y.id}>
              <div>
                <b className="text-sm">{y.name}</b>
                <p className="mt-1 text-xs text-[#6b776f]">{y.start_date} → {y.end_date}</p>
              </div>
              <div className="flex items-center gap-2">
                <span className="rounded-full bg-[#edf5e8] px-2.5 py-1 text-[10px] font-semibold">{y.status}</span>
                {y.status !== 'closed' && (
                  <button onClick={() => close(y.id)} className="rounded-lg border border-[#dfe6df] px-3 py-1.5 text-xs font-bold hover:bg-[#f5f8f5]">
                    Close Year
                  </button>
                )}
              </div>
            </div>
          ))}
          {years.length === 0 && <div className="card p-8 text-center text-sm text-[#657168]">No financial years found.</div>}
        </div>
      </div>
    </div>
  )
}
