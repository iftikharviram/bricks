import { useEffect, useMemo, useState } from 'react'
import { api } from '../lib/api'
import { InventoryItem, BhattaBatch, ProductionCircle, BhattaCost } from '../types'
import { qty, today } from '../lib/helpers'
import { Field, Modal, Actions, Stat, DataTable, Column } from '../components/shared'

export default function Bhatta() {
  const [items, setItems] = useState<InventoryItem[]>([])
  const [batches, setBatches] = useState<BhattaBatch[]>([])
  const [circles, setCircles] = useState<ProductionCircle[]>([])
  const [costs, setCosts] = useState<BhattaCost[]>([])
  const [selectedCosts, setSelectedCosts] = useState<number[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [modal, setModal] = useState(false)
  const [saving, setSaving] = useState(false)
  const [search, setSearch] = useState('')
  const [form, setForm] = useState({ batch_number: '', batch_date: today(), input_item_id: '', input_quantity: '', output_item_id: '', output_quantity: '', production_circle_id: '', notes: '' })

  async function load() {
    setLoading(true); setError('')
    try {
      const [i, b, c] = await Promise.all([api.inventoryItems(), api.bhattaBatches(), api.productionCircles('completed')])
      setItems(i); setBatches(b); setCircles(c); setCosts([]); setSelectedCosts([])
    } catch (e: any) { setError(e.message || 'Unable to load bhatta') } finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const kachi = items.filter(i => ['kachi', 'kachi_eint', 'kachi_eintain'].includes(i.item_type.toLowerCase()))
  const pakki = items.filter(i => ['pakki', 'pakki_eint', 'finished_brick', 'finished'].includes(i.item_type.toLowerCase()))
  const visible = useMemo(() => batches.filter(b => !search || b.batch_number.toLowerCase().includes(search.toLowerCase())), [batches, search])

  async function open() {
    setForm({
      ...form,
      batch_number: `B-${new Date().getFullYear()}-${String(batches.length + 1).padStart(4, '0')}`,
      batch_date: today(),
      input_item_id: kachi[0]?.id?.toString() || '',
      output_item_id: pakki[0]?.id?.toString() || '',
      input_quantity: '', output_quantity: '', production_circle_id: '', notes: ''
    })
    setSelectedCosts([]); setModal(true); await loadCosts()
  }

  async function loadCosts() {
    try { setCosts(await api.bhattaAvailableCosts()) } catch (e: any) { setError(e.message || 'Unable to load manufacturing costs') }
  }

  async function save(e: React.FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      await api.createBhattaBatch({
        batch_number: form.batch_number.trim(), batch_date: form.batch_date,
        input_item_id: Number(form.input_item_id), input_quantity: form.input_quantity,
        output_item_id: Number(form.output_item_id), output_quantity: form.output_quantity,
        production_circle_id: form.production_circle_id ? Number(form.production_circle_id) : null,
        cost_journal_entry_ids: selectedCosts, notes: form.notes || null
      })
      setModal(false); await load()
    } catch (e: any) { setError(e.message || 'Unable to complete bhatta batch') } finally { setSaving(false) }
  }

  const totalInput = batches.reduce((a, b) => a + Number(b.input_quantity), 0)
  const totalOutput = batches.reduce((a, b) => a + Number(b.output_quantity), 0)
  const itemName = (id: number) => items.find(i => i.id === id)?.name || `Item #${id}`

  const batchCols: Column<BhattaBatch>[] = [
    { key: 'batch', header: 'Batch', primary: true, render: b => <b>{b.batch_number}</b> },
    { key: 'date', header: 'Date', render: b => b.batch_date },
    { key: 'kachi', header: 'Kachi In', render: b => `${qty(b.input_quantity)} (${itemName(b.input_item_id)})` },
    { key: 'pakki', header: 'Pakki Out', render: b => `${qty(b.output_quantity)} (${itemName(b.output_item_id)})` },
    { key: 'wastage', header: 'Wastage', render: b => qty(b.wastage_quantity) },
    { key: 'total_cost', header: 'Total Cost', render: b => `PKR ${qty(b.total_cost)}` },
    { key: 'unit_cost', header: 'Cost / Eint', render: b => `PKR ${qty(b.output_unit_cost)}` },
    { key: 'circle', header: 'Circle', render: b => b.production_circle_id ? `#${b.production_circle_id}` : '—' },
  ]

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div><h1 className="text-2xl font-bold tracking-tight text-[#18251c]">Bhatta</h1><p className="mt-1 text-sm text-[#657168]">Convert Kachi Eint into Pakki Eint and automatically update inventory.</p></div>
        <button onClick={open} disabled={!kachi.length || !pakki.length} className="rounded-xl bg-[#26372b] px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50">+ Complete Bhatta Batch</button>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <Stat label="Batches" value={batches.length} />
        <Stat label="Kachi processed" value={qty(totalInput)} />
        <Stat label="Pakki produced" value={qty(totalOutput)} />
      </div>

      {error && <div className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}
      {(!kachi.length || !pakki.length) && <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">Create at least one <b>Kachi Eint</b> item and one <b>Pakki Eint</b> item in Inventory before recording a Bhatta batch.</div>}

      <section className="rounded-2xl border border-[#e1e7e2] bg-white shadow-sm">
        <div className="border-b border-[#edf0ed] p-4">
          <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search batch number..." className="input mt-0" />
        </div>
        {loading ? <div className="p-10 text-center text-sm text-[#657168]">Loading Bhatta batches...</div> : visible.length === 0 ? (
          <div className="p-10 text-center text-sm text-[#657168]">No Bhatta batches found.</div>
        ) : (
          <DataTable columns={batchCols} rows={visible} rowKey={b => b.id} minWidth={900} />
        )}
      </section>

      {modal && (
        <Modal title="New Bhatta Batch" close={() => setModal(false)}>
          <form onSubmit={save} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <Field label="Batch number"><input required value={form.batch_number} onChange={e => setForm({ ...form, batch_number: e.target.value })} className="input" /></Field>
              <Field label="Batch date"><input required type="date" value={form.batch_date} onChange={e => setForm({ ...form, batch_date: e.target.value })} className="input" /></Field>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <Field label="Kachi Eint item">
                <select required value={form.input_item_id} onChange={e => setForm({ ...form, input_item_id: e.target.value })} className="input">
                  <option value="">Select item</option>{kachi.map(i => <option key={i.id} value={i.id}>{i.name}</option>)}
                </select>
              </Field>
              <Field label="Pakki Eint item">
                <select required value={form.output_item_id} onChange={e => setForm({ ...form, output_item_id: e.target.value })} className="input">
                  <option value="">Select item</option>{pakki.map(i => <option key={i.id} value={i.id}>{i.name}</option>)}
                </select>
              </Field>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <Field label="Input quantity (Kachi)"><input required min="0.01" step="0.01" type="number" value={form.input_quantity} onChange={e => setForm({ ...form, input_quantity: e.target.value })} className="input" /></Field>
              <Field label="Output quantity (Pakki)"><input required min="0.01" step="0.01" type="number" value={form.output_quantity} onChange={e => setForm({ ...form, output_quantity: e.target.value })} className="input" /></Field>
            </div>
            <Field label="Production circle (optional)">
              <select value={form.production_circle_id} onChange={e => setForm({ ...form, production_circle_id: e.target.value })} className="input">
                <option value="">None</option>{circles.map(c => <option key={c.id} value={c.id}>Circle {c.circle_number}</option>)}
              </select>
            </Field>
            {costs.length > 0 && (
              <div>
                <label className="block text-sm font-medium text-[#3d4b40]">Manufacturing costs to allocate</label>
                <div className="mt-2 max-h-40 space-y-2 overflow-y-auto rounded-xl border border-[#edf0ed] p-3">
                  {costs.map(c => (
                    <label key={c.journal_entry_id} className="flex items-center gap-2 text-xs">
                      <input type="checkbox" checked={selectedCosts.includes(c.journal_entry_id)} onChange={e => {
                        if (e.target.checked) setSelectedCosts([...selectedCosts, c.journal_entry_id])
                        else setSelectedCosts(selectedCosts.filter(id => id !== c.journal_entry_id))
                      }} />
                      <span>{c.entry_number} — {c.description} — PKR {qty(c.amount)}</span>
                    </label>
                  ))}
                </div>
              </div>
            )}
            <Field label="Notes"><textarea rows={2} value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })} className="input" /></Field>
            <Actions saving={saving} label="Complete Batch" onCancel={() => setModal(false)} />
          </form>
        </Modal>
      )}
    </div>
  )
}
