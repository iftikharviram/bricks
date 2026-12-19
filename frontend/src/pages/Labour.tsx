import { useEffect, useMemo, useState } from 'react'
import { api } from '../lib/api'
import { PartyMinimal, Labourer, LabourBalance, LabourKhata } from '../types'
import { money, today } from '../lib/helpers'
import { Field, Modal, Actions, DataTable, Column } from '../components/shared'

const types = [['thapaire', 'Thapaire'], ['bharai', 'Bharai'], ['jalai', 'Jalai'], ['nakasi', 'Nakasi']]
const methods = [['per_eint', 'Per Eint'], ['monthly_salary', 'Monthly Salary']]

export default function Labour() {
  const [labourers, setLabourers] = useState<Labourer[]>([])
  const [parties, setParties] = useState<PartyMinimal[]>([])
  const [search, setSearch] = useState('')
  const [type, setType] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [modal, setModal] = useState<'labourer' | 'advance' | 'adjustment' | 'khata' | null>(null)
  const [selected, setSelected] = useState<Labourer | null>(null)
  const [khata, setKhata] = useState<LabourKhata | null>(null)
  const [balance, setBalance] = useState<LabourBalance | null>(null)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState({ party_id: '', labour_type: 'thapaire', payment_method: 'per_eint', joining_date: today(), amount: '', date: today(), description: '' })

  const partyMap = useMemo(() => new Map(parties.map(p => [p.id, p])), [parties])

  async function load() {
    setLoading(true); setError('')
    try {
      const [ls, ps] = await Promise.all([api.labourers(type), api.parties('', 'labour')])
      setLabourers(ls); setParties(ps)
    } catch (e: any) { setError(e.message || 'Unable to load labour') } finally { setLoading(false) }
  }

  useEffect(() => { load() }, [type])
  useEffect(() => {
    if (modal !== 'khata') return
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') setModal(null) }
    window.addEventListener('keydown', onKey)
    return () => { document.body.style.overflow = prev; window.removeEventListener('keydown', onKey) }
  }, [modal])

  const visible = labourers.filter(l => {
    const p = partyMap.get(l.party_id)
    return !search || p?.name.toLowerCase().includes(search.toLowerCase()) || p?.phone?.includes(search)
  })

  const stats = {
    total: labourers.length,
    thapaire: labourers.filter(x => x.labour_type === 'thapaire').length,
    bharai: labourers.filter(x => x.labour_type === 'bharai').length,
    jalai: labourers.filter(x => x.labour_type === 'jalai').length,
    nakasi: labourers.filter(x => x.labour_type === 'nakasi').length,
  }

  function openLabourer() {
    setForm({ party_id: parties[0]?.id?.toString() || '', labour_type: 'thapaire', payment_method: 'per_eint', joining_date: today(), amount: '', date: today(), description: '' })
    setModal('labourer')
  }

  function openMoney(kind: 'advance' | 'adjustment', l: Labourer) {
    setSelected(l); setForm(f => ({ ...f, amount: '', date: today(), description: '' })); setModal(kind)
  }

  async function saveLabourer(e: React.FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      await api.createLabourer({ party_id: Number(form.party_id), labour_type: form.labour_type, payment_method: form.payment_method, joining_date: form.joining_date || null })
      setModal(null); await load()
    } catch (e: any) { setError(e.message || 'Unable to create labourer') } finally { setSaving(false) }
  }

  async function saveMoney(e: React.FormEvent) {
    e.preventDefault(); if (!selected) return; setSaving(true); setError('')
    try {
      const payload = { labourer_id: selected.id, party_id: selected.party_id, amount: form.amount, date: form.date, description: form.description || null }
      if (modal === 'advance') await api.createAdvance({ ...payload, advance_date: payload.date })
      else await api.createAdjustment({ ...payload, adjustment_date: payload.date })
      setModal(null); await load()
    } catch (e: any) { setError(e.message || 'Unable to save transaction') } finally { setSaving(false) }
  }

  async function openKhata(l: Labourer) {
    setSelected(l); setError('')
    try {
      const [k, b] = await Promise.all([api.labourKhata(l.id), api.labourBalance(l.id)])
      setKhata(k); setBalance(b); setModal('khata')
    } catch (e: any) { setError(e.message || 'Unable to load labour khata') }
  }

  const cols: Column<Labourer>[] = [
    { key: 'labourer', header: 'Labourer', primary: true, render: l => { const p = partyMap.get(l.party_id); return (<><div className="font-semibold text-[#26372b]">{p?.name || `Party #${l.party_id}`}</div><div className="text-xs text-[#89938b]">{p?.phone || 'No phone'}</div></>) } },
    { key: 'type', header: 'Type', render: l => <span className="capitalize">{l.labour_type}</span> },
    { key: 'payment', header: 'Payment', render: l => l.payment_method === 'per_eint' ? 'Per Eint' : 'Monthly Salary' },
    { key: 'joining', header: 'Joining', render: l => l.joining_date || '—' },
    { key: 'actions', header: 'Actions', align: 'right', actions: true, render: l => (<><button onClick={() => openMoney('advance', l)} className="whitespace-nowrap rounded-lg border border-[#d9e0da] px-3 py-1.5 text-xs font-semibold">Advance</button><button onClick={() => openMoney('adjustment', l)} className="whitespace-nowrap rounded-lg border border-[#d9e0da] px-3 py-1.5 text-xs font-semibold">Adjustment</button><button onClick={() => openKhata(l)} className="whitespace-nowrap rounded-lg bg-[#26372b] px-3 py-1.5 text-xs font-semibold text-white">Khata</button></>) },
  ]

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div><h1 className="text-2xl font-bold tracking-tight text-[#18251c]">Labour</h1><p className="mt-1 text-sm text-[#657168]">Manage Thapaire, Bharai, Jalai and Nakasi workers, advances and Khata.</p></div>
        <button onClick={openLabourer} disabled={!parties.length} className="rounded-xl bg-[#26372b] px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50">+ Add Labourer</button>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        {[['Total', stats.total], ['Thapaire', stats.thapaire], ['Bharai', stats.bharai], ['Jalai', stats.jalai], ['Nakasi', stats.nakasi]].map(([l, v]) => (
          <div key={String(l)} className="rounded-2xl border border-[#e1e7e2] bg-white p-4 shadow-sm">
            <div className="text-xs font-semibold uppercase tracking-wide text-[#7a857c]">{l}</div>
            <div className="mt-1 text-2xl font-bold text-[#18251c]">{v}</div>
          </div>
        ))}
      </div>

      {!parties.length && <div className="rounded-xl bg-amber-50 px-4 py-3 text-sm text-amber-800">Create a party with the Labour role first. The labour record is linked to that party's Khata.</div>}

      <div className="rounded-2xl border border-[#e1e7e2] bg-white shadow-sm">
        <div className="flex flex-col gap-3 border-b border-[#edf0ed] p-4 md:flex-row">
          <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search labourer..." className="w-full rounded-xl border border-[#d9e0da] px-3.5 py-2.5 text-[16px] outline-none md:max-w-sm md:text-sm" />
          <select value={type} onChange={e => setType(e.target.value)} className="rounded-xl border border-[#d9e0da] bg-white px-3.5 py-2.5 text-sm">
            <option value="">All labour types</option>
            {types.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        </div>
        {error && <div className="mx-4 mt-4 rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>}
        {loading ? <div className="p-10 text-center text-sm text-[#657168]">Loading labourers...</div> : visible.length === 0 ? (
          <div className="p-10 text-center text-sm text-[#657168]">No labourers found.</div>
        ) : (
          <DataTable columns={cols} rows={visible} rowKey={l => l.id} minWidth={900} empty="No labourers found." />
        )}
      </div>

      {modal === 'labourer' && (
        <Modal title="Add Labourer" close={() => setModal(null)}>
          <form onSubmit={saveLabourer} className="space-y-4">
            <Field label="Labour party">
              <select required value={form.party_id} onChange={e => setForm({ ...form, party_id: e.target.value })} className="input">
                {parties.map(p => <option key={p.id} value={p.id}>{p.name}{p.phone ? ` - ${p.phone}` : ''}</option>)}
              </select>
            </Field>
            <Field label="Labour type">
              <select value={form.labour_type} onChange={e => setForm({ ...form, labour_type: e.target.value })} className="input">
                {types.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
            </Field>
            <Field label="Payment method">
              <select value={form.payment_method} onChange={e => setForm({ ...form, payment_method: e.target.value })} className="input">
                {methods.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
            </Field>
            <Field label="Joining date"><input type="date" value={form.joining_date} onChange={e => setForm({ ...form, joining_date: e.target.value })} className="input" /></Field>
            <Actions saving={saving} label="Save Labourer" />
          </form>
        </Modal>
      )}

      {(modal === 'advance' || modal === 'adjustment') && (
        <Modal title={modal === 'advance' ? 'Record Advance' : 'Record Adjustment'} close={() => setModal(null)}>
          <form onSubmit={saveMoney} className="space-y-4">
            <div className="rounded-xl bg-[#f7f9f7] p-3 text-sm">
              <b>{selected && partyMap.get(selected.party_id)?.name}</b>
              <div className="text-xs text-[#657168]">{modal === 'advance' ? 'Advance is recorded in Naam.' : 'Adjustment is recorded in Jama against outstanding advance.'}</div>
            </div>
            <Field label="Amount"><input required min="0.01" step="0.01" type="number" value={form.amount} onChange={e => setForm({ ...form, amount: e.target.value })} className="input" /></Field>
            <Field label="Date"><input required type="date" value={form.date} onChange={e => setForm({ ...form, date: e.target.value })} className="input" /></Field>
            <Field label="Description"><textarea rows={2} value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} className="input" /></Field>
            <Actions saving={saving} label={modal === 'advance' ? 'Save Advance' : 'Save Adjustment'} />
          </form>
        </Modal>
      )}

      {modal === 'khata' && khata && (
        <div className="fixed inset-0 z-50 bg-black/40 p-0 sm:p-8">
          <div className="mx-auto flex h-full max-w-6xl flex-col rounded-none bg-white shadow-xl sm:rounded-2xl">
            <div className="flex items-start justify-between border-b border-[#edf0ed] p-4">
              <div><h2 className="text-lg font-bold text-[#18251c]">{khata.labourer_name} — Labour Khata</h2><p className="text-xs text-[#7a857c]">Date · Detail · Naam · Jama · Baaqi</p></div>
              <button onClick={() => setModal(null)} aria-label="Close" className="grid h-10 w-10 shrink-0 place-items-center rounded-lg text-xl text-[#7a857c] hover:bg-[#f5f7f5]">×</button>
            </div>
            <div className="grid grid-cols-2 gap-3 p-4 md:grid-cols-4">
              {[['Total Naam', khata.total_naam], ['Total Jama', khata.total_jama], ['Closing Baaqi', khata.closing_balance], ['Net Payable', balance?.net_payable || '0']].map(([l, v]) => (
                <div key={String(l)} className="rounded-xl bg-[#f7f9f7] p-3">
                  <div className="text-xs text-[#7a857c]">{l}</div>
                  <div className="mt-1 font-bold text-[#26372b]">{money(String(v))}</div>
                </div>
              ))}
            </div>
            <div className="flex-1 overflow-auto">
              <DataTable
                sticky
                minWidth={800}
                columns={[
                  { key: 'date', header: 'Date', primary: true, render: e => e.date },
                  { key: 'detail', header: 'Detail', render: e => e.detail },
                  { key: 'naam', header: 'Naam', align: 'right', render: e => Number(e.naam) ? money(e.naam) : '—' },
                  { key: 'jama', header: 'Jama', align: 'right', render: e => Number(e.jama) ? money(e.jama) : '—' },
                  { key: 'baaqi', header: 'Baaqi', align: 'right', render: e => <b>{money(e.baaqi)}</b> },
                ]}
                rows={khata.entries}
                rowKey={e => e.entry_number}
                empty="No khata entries yet."
              />
            </div>
            <div className="border-t border-[#edf0ed] p-4 text-right text-sm">
              <span className="text-[#657168]">Status: </span>
              <b>{balance?.balance_side?.replaceAll('_', ' ') || khata.balance_side.replaceAll('_', ' ')}</b>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
