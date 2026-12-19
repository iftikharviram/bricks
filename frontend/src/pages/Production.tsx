import { useEffect, useMemo, useState, useRef } from 'react'
import { api } from '../lib/api'
import { ProductionCircle, Labourer, PartyMinimal, ProductionRecord, ProductionSettlement } from '../types'
import { money, qty, today } from '../lib/helpers'
import { Field, Modal, Actions, Stat, Mini, DataTable, Column } from '../components/shared'

const stages = [['thapaire', 'Thapaire'], ['bharai', 'Bharai'], ['nakasi', 'Nakasi']]

export default function Production() {
  const [circles, setCircles] = useState<ProductionCircle[]>([])
  const [labourers, setLabourers] = useState<Labourer[]>([])
  const [parties, setParties] = useState<PartyMinimal[]>([])
  const [selected, setSelected] = useState<ProductionCircle | null>(null)
  const [records, setRecords] = useState<ProductionRecord[]>([])
  const [settlements, setSettlements] = useState<ProductionSettlement[]>([])
  const [status, setStatus] = useState('')
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [modal, setModal] = useState<'circle' | 'record' | 'close' | null>(null)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState({ circle_number: '', start_date: today(), notes: '', labourer_id: '', production_date: today(), quantity: '', stage: 'thapaire', record_notes: '', settlement_date: today() })
  const detailRef = useRef<HTMLDivElement>(null)

  const partyMap = useMemo(() => new Map(parties.map(p => [p.id, p])), [parties])
  const labourMap = useMemo(() => new Map(labourers.map(l => [l.id, l])), [labourers])

  async function load() {
    setLoading(true); setError('')
    try {
      const [c, l, p] = await Promise.all([api.productionCircles(status), api.labourers(), api.parties('', 'labour')])
      setCircles(c); setLabourers(l); setParties(p)
    } catch (e: any) { setError(e.message || 'Unable to load production') } finally { setLoading(false) }
  }

  useEffect(() => { load() }, [status])

  async function selectCircle(c: ProductionCircle) {
    setSelected(c); setError('')
    if (window.innerWidth < 1280) requestAnimationFrame(() => detailRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }))
    try {
      const [r, s] = await Promise.all([api.productionRecords(c.id), api.productionSettlements(c.id)])
      setRecords(r); setSettlements(s)
    } catch (e: any) { setError(e.message || 'Unable to load production details') }
  }

  function openCircle() { setForm({ ...form, circle_number: '', start_date: today(), notes: '' }); setModal('circle') }
  function openRecord() { if (!selected) return; setForm({ ...form, labourer_id: '', production_date: selected.start_date, quantity: '', stage: 'thapaire', record_notes: '' }); setModal('record') }
  function openClose() { if (selected) setForm({ ...form, settlement_date: today() }); setModal('close') }

  async function saveCircle(e: React.FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try { await api.createProductionCircle({ circle_number: form.circle_number, start_date: form.start_date, notes: form.notes || null }); setModal(null); await load() } catch (e: any) { setError(e.message || 'Unable to create circle') } finally { setSaving(false) }
  }

  async function saveRecord(e: React.FormEvent) {
    e.preventDefault(); if (!selected) return; setSaving(true); setError('')
    try {
      await api.createProductionRecord(selected.id, { labourer_id: Number(form.labourer_id), production_date: form.production_date, quantity: form.quantity, stage: form.stage, notes: form.record_notes || null })
      setModal(null); await selectCircle(selected)
    } catch (e: any) { setError(e.message || 'Unable to save production record') } finally { setSaving(false) }
  }

  async function closeCircle(e: React.FormEvent) {
    e.preventDefault(); if (!selected) return; setSaving(true); setError('')
    try {
      await api.closeProductionCircle(selected.id, form.settlement_date)
      setModal(null); await load()
      const fresh = circles.find(x => x.id === selected.id)
      if (fresh) await selectCircle({ ...fresh, status: 'completed', end_date: form.settlement_date })
    } catch (e: any) { setError(e.message || 'Unable to finalize circle') } finally { setSaving(false) }
  }

  const visibleCircles = circles.filter(c => !search || c.circle_number.toLowerCase().includes(search.toLowerCase()) || c.notes?.toLowerCase().includes(search.toLowerCase()))
  const totals = { quantity: records.reduce((a, r) => a + Number(r.quantity), 0), amount: records.reduce((a, r) => a + Number(r.amount), 0) }
  const stageRecords = (stage: string) => records.filter(r => r.stage === stage)
  const selectedLabourers = selected ? labourers.filter(l => ['thapaire', 'bharai', 'nakasi'].includes(l.labour_type)) : []

  const recordCols: Column<ProductionRecord>[] = [
    { key: 'date', header: 'Date', render: r => r.production_date },
    { key: 'labourer', header: 'Labourer', render: r => { const l = labourMap.get(r.labourer_id); const p = l && partyMap.get(l.party_id); return p?.name || `Labourer #${r.labourer_id}` } },
    { key: 'stage', header: 'Stage', render: r => <span className="capitalize">{r.stage}</span> },
    { key: 'quantity', header: 'Quantity', align: 'right', render: r => qty(r.quantity) },
    { key: 'rate', header: 'Rate', align: 'right', render: r => money(r.rate) },
    { key: 'amount', header: 'Amount', align: 'right', render: r => <b>{money(r.amount)}</b> },
  ]
  const settlementCols: Column<ProductionSettlement>[] = [
    { key: 'labourer', header: 'Labourer', primary: true, render: s => { const l = labourMap.get(s.labourer_id); const p = l && partyMap.get(l.party_id); return p?.name || `Labourer #${s.labourer_id}` } },
    { key: 'earning', header: 'Earning', align: 'right', render: s => money(s.gross_earning) },
    { key: 'advance', header: 'Advance', align: 'right', render: s => money(s.advance_amount) },
    { key: 'adjustment', header: 'Adjustment', align: 'right', render: s => money(s.adjustment_amount) },
    { key: 'net', header: 'Net', align: 'right', render: s => <b>{money(s.net_amount)}</b> },
    { key: 'status', header: 'Status', render: s => <span className="capitalize">{s.status}</span> },
  ]

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div><h1 className="text-2xl font-bold tracking-tight text-[#18251c]">Production</h1><p className="mt-1 text-sm text-[#657168]">Manage production circles, daily Kachi Eint work and circle finalization.</p></div>
        <button onClick={openCircle} className="rounded-xl bg-[#26372b] px-4 py-2.5 text-sm font-semibold text-white">+ New Production Circle</button>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat label="Open circles" value={circles.filter(c => c.status === 'open').length} />
        <Stat label="Completed" value={circles.filter(c => c.status === 'completed').length} />
        <Stat label="Records" value={records.length} />
        <Stat label="Current earning" value={money(totals.amount)} />
      </div>

      {error && <div className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}

      <div className="grid gap-5 xl:grid-cols-[390px_1fr]">
        <section className="rounded-2xl border border-[#e1e7e2] bg-white shadow-sm">
          <div className="border-b border-[#edf0ed] p-4">
            <div className="flex gap-2">
              <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search circle..." className="input" />
              <select value={status} onChange={e => setStatus(e.target.value)} className="rounded-xl border border-[#d9e0da] bg-white px-3 text-sm">
                <option value="">All</option><option value="open">Open</option><option value="completed">Completed</option>
              </select>
            </div>
          </div>
          {loading ? <div className="p-10 text-center text-sm text-[#657168]">Loading circles...</div> : visibleCircles.length === 0 ? (
            <div className="p-10 text-center text-sm text-[#657168]">No production circles found.</div>
          ) : (
            <div className="divide-y divide-[#edf0ed]">
              {visibleCircles.map(c => (
                <button key={c.id} onClick={() => selectCircle(c)} className={`w-full p-4 text-left transition hover:bg-[#f7f9f7] ${selected?.id === c.id ? 'bg-[#f1f5f1]' : ''}`}>
                  <div className="flex items-center justify-between">
                    <div className="font-semibold text-[#26372b]">Circle {c.circle_number}</div>
                    <span className={`rounded-full px-2 py-1 text-[11px] font-semibold ${c.status === 'open' ? 'bg-amber-50 text-amber-700' : 'bg-green-50 text-green-700'}`}>{c.status}</span>
                  </div>
                  <div className="mt-1 text-xs text-[#657168]">Started {c.start_date}{c.end_date ? ` • Ended ${c.end_date}` : ''}</div>
                  {c.notes && <div className="mt-2 line-clamp-2 text-xs text-[#89938b]">{c.notes}</div>}
                </button>
              ))}
            </div>
          )}
        </section>

        <section ref={detailRef} className="scroll-mt-24 rounded-2xl border border-[#e1e7e2] bg-white shadow-sm">
          {!selected ? (
            <div className="grid min-h-[430px] place-items-center p-8 text-center text-sm text-[#657168]">
              <div><div className="text-4xl">🏭</div><div className="mt-3 font-semibold text-[#26372b]">Select a production circle</div><div className="mt-1">Daily labour production records will appear here.</div></div>
            </div>
          ) : (
            <>
              <div className="flex flex-col gap-3 border-b border-[#edf0ed] p-4 md:flex-row md:items-center md:justify-between">
                <div><h2 className="text-lg font-bold text-[#18251c]">Circle {selected.circle_number}</h2><p className="text-xs text-[#657168]">{selected.start_date}{selected.end_date ? ` → ${selected.end_date}` : ''}</p></div>
                <div className="flex gap-2">
                  {selected.status === 'open' && (
                    <>
                      <button onClick={openRecord} className="rounded-xl border border-[#d9e0da] px-3 py-2 text-xs font-semibold">+ Production Entry</button>
                      <button onClick={openClose} className="rounded-xl bg-[#26372b] px-3 py-2 text-xs font-semibold text-white">Finalize Circle</button>
                    </>
                  )}
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3 p-4 sm:grid-cols-4">
                <Mini label="Total quantity" value={qty(totals.quantity)} />
                <Mini label="Total earning" value={money(totals.amount)} />
                <Mini label="Entries" value={records.length} />
                <Mini label="Settlements" value={settlements.length} />
              </div>
              <div className="border-t border-[#edf0ed]">
                <div className="flex gap-1 overflow-x-auto border-b border-[#edf0ed] px-4 pt-3">
                  {stages.map(([v, l]) => <div key={v} className="whitespace-nowrap rounded-t-lg px-3 py-2 text-xs font-semibold text-[#657168]">{l}: {stageRecords(v).length}</div>)}
                </div>
                <DataTable columns={recordCols} rows={records} rowKey={r => r.id} minWidth={850} empty="No production entries yet." />
              </div>
              {settlements.length > 0 && (
                <div className="border-t border-[#edf0ed] p-4">
                  <h3 className="font-semibold text-[#26372b]">Circle Labour Settlements</h3>
                  <DataTable columns={settlementCols} rows={settlements} rowKey={s => s.id} minWidth={700} />
                </div>
              )}
            </>
          )}
        </section>
      </div>

      {modal === 'circle' && (
        <Modal title="New Production Circle" close={() => setModal(null)}>
          <form onSubmit={saveCircle} className="space-y-4">
            <Field label="Circle number"><input required value={form.circle_number} onChange={e => setForm({ ...form, circle_number: e.target.value })} placeholder="e.g. 2026-01" className="input" /></Field>
            <Field label="Start date"><input required type="date" value={form.start_date} onChange={e => setForm({ ...form, start_date: e.target.value })} className="input" /></Field>
            <Field label="Notes"><textarea rows={3} value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })} className="input" /></Field>
            <Actions saving={saving} label="Create Circle" />
          </form>
        </Modal>
      )}

      {modal === 'record' && (
        <Modal title={`Production Entry — Circle ${selected?.circle_number}`} close={() => setModal(null)}>
          <form onSubmit={saveRecord} className="space-y-4">
            <Field label="Labourer">
              <select required value={form.labourer_id} onChange={e => setForm({ ...form, labourer_id: e.target.value })} className="input">
                <option value="">Select labourer</option>
                {selectedLabourers.map(l => { const p = partyMap.get(l.party_id); return <option key={l.id} value={l.id}>{p?.name || `Labourer #${l.id}`} — {l.labour_type}</option> })}
              </select>
            </Field>
            <Field label="Stage">
              <select value={form.stage} onChange={e => setForm({ ...form, stage: e.target.value })} className="input">
                {stages.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
            </Field>
            <Field label="Production date"><input required type="date" min={selected?.start_date} value={form.production_date} onChange={e => setForm({ ...form, production_date: e.target.value })} className="input" /></Field>
            <Field label="Kachi Eint quantity">
              <input required min="0.01" step="0.01" type="number" value={form.quantity} onChange={e => setForm({ ...form, quantity: e.target.value })} className="input" />
              <div className="mt-1 text-xs text-[#89938b]">The system automatically applies the labourer's effective rate.</div>
            </Field>
            <Field label="Notes"><textarea rows={2} value={form.record_notes} onChange={e => setForm({ ...form, record_notes: e.target.value })} className="input" /></Field>
            <Actions saving={saving} label="Save Production" />
          </form>
        </Modal>
      )}

      {modal === 'close' && (
        <Modal title="Finalize Production Circle" close={() => setModal(null)}>
          <form onSubmit={closeCircle} className="space-y-4">
            <div className="rounded-xl bg-amber-50 p-3 text-sm text-amber-800">Finalization locks this circle, posts production earnings, prepares labour settlements and calculates Jamadaar commission where applicable.</div>
            <Field label="Settlement / end date"><input required type="date" min={selected?.start_date} value={form.settlement_date} onChange={e => setForm({ ...form, settlement_date: e.target.value })} className="input" /></Field>
            <Actions saving={saving} label="Finalize Circle" />
          </form>
        </Modal>
      )}
    </div>
  )
}
