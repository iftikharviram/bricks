import { useEffect, useMemo, useState, useRef } from 'react'
import { api } from '../lib/api'
import { InventoryItem, InventoryMovement } from '../types'
import { money, qty, today } from '../lib/helpers'
import { Field, Modal, Actions, Stat, Mini, DataTable, Column } from '../components/shared'

export default function Inventory() {
  const [items, setItems] = useState<InventoryItem[]>([])
  const [movements, setMovements] = useState<InventoryMovement[]>([])
  const [selected, setSelected] = useState<InventoryItem | null>(null)
  const [valuation, setValuation] = useState('0')
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [modal, setModal] = useState<'item' | 'movement' | null>(null)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState({ name: '', item_type: 'kachi', unit: 'eint', movement_date: today(), movement_type: 'in', quantity: '', unit_cost: '', notes: '' })
  const detailRef = useRef<HTMLDivElement>(null)

  async function load() {
    setLoading(true); setError('')
    try {
      const [i, v] = await Promise.all([api.inventoryItems(), api.inventoryValuation()])
      setItems(i); setValuation(v.inventory_value)
      if (selected) {
        const fresh = i.find((x: InventoryItem) => x.id === selected.id)
        if (fresh) { setSelected(fresh); setMovements(await api.inventoryMovements(fresh.id)) }
      }
    } catch (e: any) { setError(e.message || 'Unable to load inventory') } finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const visible = useMemo(() => items.filter(i => !search || i.name.toLowerCase().includes(search.toLowerCase()) || i.item_type.toLowerCase().includes(search.toLowerCase())), [items, search])

  async function choose(i: InventoryItem) {
    setSelected(i); setError('')
    if (window.innerWidth < 1280) requestAnimationFrame(() => detailRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }))
    try { setMovements(await api.inventoryMovements(i.id)) } catch (e: any) { setError(e.message || 'Unable to load stock movements') }
  }

  function newItem() { setForm({ ...form, name: '', item_type: 'kachi', unit: 'eint' }); setModal('item') }
  function newMovement() { if (!selected) return; setForm({ ...form, movement_date: today(), movement_type: 'in', quantity: '', unit_cost: '', notes: '' }); setModal('movement') }

  async function saveItem(e: React.FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try { await api.createInventoryItem({ name: form.name.trim(), item_type: form.item_type, unit: form.unit.trim() }); setModal(null); await load() } catch (e: any) { setError(e.message || 'Unable to create item') } finally { setSaving(false) }
  }

  async function saveMovement(e: React.FormEvent) {
    e.preventDefault(); if (!selected) return; setSaving(true); setError('')
    try {
      await api.createInventoryMovement({ inventory_item_id: selected.id, movement_date: form.movement_date, movement_type: form.movement_type, quantity: form.quantity, unit_cost: form.movement_type === 'in' ? form.unit_cost : '0', notes: form.notes || null })
      setModal(null); await load()
    } catch (e: any) { setError(e.message || 'Unable to save movement') } finally { setSaving(false) }
  }

  const totalStock = items.reduce((a, i) => a + Number(i.current_stock || 0), 0)

  const movementCols: Column<InventoryMovement>[] = [
    { key: 'date', header: 'Date', render: m => m.movement_date },
    { key: 'type', header: 'Type', render: m => <span className={`rounded-full px-2 py-1 text-xs font-semibold ${m.movement_type === 'in' ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-700'}`}>{m.movement_type === 'in' ? 'Stock In' : 'Stock Out'}</span> },
    { key: 'quantity', header: 'Quantity', align: 'right', render: m => qty(m.quantity) },
    { key: 'unit_cost', header: 'Unit Cost', align: 'right', render: m => money(m.unit_cost) },
    { key: 'total_cost', header: 'Total Cost', align: 'right', render: m => <b>{money(m.total_cost)}</b> },
    { key: 'reference', header: 'Reference', render: m => <span className="text-xs text-[#89938b]">{m.reference_type ? `${m.reference_type} #${m.reference_id}` : '—'}</span> },
  ]

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div><h1 className="text-2xl font-bold tracking-tight text-[#18251c]">Inventory</h1><p className="mt-1 text-sm text-[#657168]">Kachi Eint, Pakki Eint and other stock with weighted-average costing.</p></div>
        <button onClick={newItem} className="rounded-xl bg-[#26372b] px-4 py-2.5 text-sm font-semibold text-white">+ New Item</button>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <Stat label="Active items" value={items.length} />
        <Stat label="Total quantity" value={qty(totalStock)} />
        <Stat label="Inventory value" value={money(valuation)} />
      </div>

      {error && <div className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}

      <div className="grid gap-5 xl:grid-cols-[430px_1fr]">
        <section className="rounded-2xl border border-[#e1e7e2] bg-white shadow-sm">
          <div className="border-b border-[#edf0ed] p-4">
            <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search inventory..." className="input mt-0" />
          </div>
          {loading ? <div className="p-10 text-center text-sm text-[#657168]">Loading inventory...</div> : visible.length === 0 ? (
            <div className="p-10 text-center text-sm text-[#657168]">No inventory items found.</div>
          ) : (
            <div className="divide-y divide-[#edf0ed]">
              {visible.map(i => (
                <button key={i.id} onClick={() => choose(i)} className={`w-full p-4 text-left hover:bg-[#f7f9f7] ${selected?.id === i.id ? 'bg-[#f1f5f1]' : ''}`}>
                  <div className="flex items-center justify-between">
                    <div className="font-semibold text-[#26372b]">{i.name}</div>
                    <span className="rounded-full bg-[#eef3ee] px-2 py-1 text-[11px] font-semibold text-[#3d5142]">{i.item_type}</span>
                  </div>
                  <div className="mt-2 flex justify-between text-xs text-[#657168]">
                    <span>{qty(i.current_stock)} {i.unit}</span>
                    <span>Avg cost {money(i.average_cost)}</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </section>

        <section ref={detailRef} className="scroll-mt-24 rounded-2xl border border-[#e1e7e2] bg-white shadow-sm">
          {!selected ? (
            <div className="grid min-h-[430px] place-items-center p-8 text-center text-sm text-[#657168]">
              <div><div className="text-4xl">📦</div><div className="mt-3 font-semibold text-[#26372b]">Select an inventory item</div><div className="mt-1">Stock movements and costing details will appear here.</div></div>
            </div>
          ) : (
            <>
              <div className="flex flex-col gap-3 border-b border-[#edf0ed] p-4 md:flex-row md:items-center md:justify-between">
                <div><h2 className="text-lg font-bold text-[#18251c]">{selected.name}</h2><p className="text-xs text-[#657168]">{selected.item_type} · Unit: {selected.unit}</p></div>
                <button onClick={newMovement} className="rounded-xl bg-[#26372b] px-3 py-2 text-xs font-semibold text-white">+ Stock Movement</button>
              </div>
              <div className="grid grid-cols-2 gap-3 p-4 sm:grid-cols-3">
                <Mini label="Current stock" value={`${qty(selected.current_stock)} ${selected.unit}`} />
                <Mini label="Average cost" value={money(selected.average_cost)} />
                <Mini label="Stock value" value={money(Number(selected.current_stock) * Number(selected.average_cost))} />
              </div>
              <div className="border-t border-[#edf0ed]">
                <DataTable columns={movementCols} rows={movements} rowKey={m => m.id} minWidth={720} empty="No movements yet." />
              </div>
            </>
          )}
        </section>
      </div>

      {modal === 'item' && (
        <Modal title="New Inventory Item" close={() => setModal(null)}>
          <form onSubmit={saveItem} className="space-y-4">
            <Field label="Item name"><input required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} className="input" placeholder="Kachi Eint" /></Field>
            <Field label="Item type">
              <select value={form.item_type} onChange={e => setForm({ ...form, item_type: e.target.value })} className="input">
                <option value="kachi">Kachi Eint</option><option value="pakki">Pakki Eint</option><option value="fuel">Fuel</option><option value="material">Material</option><option value="other">Other</option>
              </select>
            </Field>
            <Field label="Unit"><input required value={form.unit} onChange={e => setForm({ ...form, unit: e.target.value })} className="input" placeholder="eint / kg / litre" /></Field>
            <Actions saving={saving} label="Save Item" onCancel={() => setModal(null)} />
          </form>
        </Modal>
      )}

      {modal === 'movement' && (
        <Modal title={`Stock Movement — ${selected?.name || ''}`} close={() => setModal(null)}>
          <form onSubmit={saveMovement} className="space-y-4">
            <Field label="Movement date"><input required type="date" value={form.movement_date} onChange={e => setForm({ ...form, movement_date: e.target.value })} className="input" /></Field>
            <Field label="Movement type">
              <select value={form.movement_type} onChange={e => setForm({ ...form, movement_type: e.target.value })} className="input">
                <option value="in">Stock In</option><option value="out">Stock Out</option>
              </select>
            </Field>
            <Field label="Quantity"><input required min="0.01" step="0.01" type="number" value={form.quantity} onChange={e => setForm({ ...form, quantity: e.target.value })} className="input" /></Field>
            {form.movement_type === 'in' && <Field label="Unit cost"><input required min="0" step="0.01" type="number" value={form.unit_cost} onChange={e => setForm({ ...form, unit_cost: e.target.value })} className="input" /></Field>}
            <Field label="Notes"><textarea value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })} className="input" rows={2} /></Field>
            <Actions saving={saving} label="Save Movement" onCancel={() => setModal(null)} />
          </form>
        </Modal>
      )}
    </div>
  )
}
