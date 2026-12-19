import { useEffect, useMemo, useState } from 'react'
import { api } from '../lib/api'
import { InventoryItem, PartyMinimal, Customer, Supplier, Sale, Purchase } from '../types'
import { money, qty, today } from '../lib/helpers'
import { Field, Modal, Actions, Stat, DataTable, Column } from '../components/shared'

export default function SalesPurchases() {
  const [tab, setTab] = useState<'sales' | 'purchases'>('sales')
  const [items, setItems] = useState<InventoryItem[]>([])
  const [customers, setCustomers] = useState<Customer[]>([])
  const [suppliers, setSuppliers] = useState<Supplier[]>([])
  const [parties, setParties] = useState<PartyMinimal[]>([])
  const [sales, setSales] = useState<Sale[]>([])
  const [purchases, setPurchases] = useState<Purchase[]>([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [modal, setModal] = useState(false)

  const [saleForm, setSaleForm] = useState({ customer_id: '', date: today(), item_id: '', quantity: '', rate: '', paid: '', sale_type: 'cash', notes: '' })
  const [purchaseForm, setPurchaseForm] = useState({ supplier_id: '', date: today(), item_id: '', quantity: '', rate: '', paid: '', notes: '' })

  async function load() {
    setLoading(true); setError('')
    try {
      const [i, c, s, sa, pu, p] = await Promise.all([api.inventoryItems(), api.customers(), api.suppliers(), api.sales(), api.purchases(), api.parties('', '')])
      setItems(i); setCustomers(c); setSuppliers(s); setSales(sa); setPurchases(pu); setParties(p)
    } catch (e: any) { setError(e.message || 'Unable to load sales and purchases') } finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const stockItems = items.filter(i => ['pakki', 'pakki_eint', 'finished_brick', 'finished'].includes(i.item_type.toLowerCase()))
  const totalSales = sales.reduce((a, x) => a + Number(x.total_amount), 0)
  const totalPurchases = purchases.reduce((a, x) => a + Number(x.total_amount), 0)
  const customerPartyIds = new Set(customers.map(c => c.party_id))
  const supplierPartyIds = new Set(suppliers.map(s => s.party_id))
  const customerCandidates = parties.filter(p => p.roles.includes('customer') && !customerPartyIds.has(p.id))
  const supplierCandidates = parties.filter(p => p.roles.includes('supplier') && !supplierPartyIds.has(p.id))

  function openCreate() { setError(''); setModal(true) }

  async function ensureParty(kind: 'customer' | 'supplier', partyId: number) {
    if (kind === 'customer') await api.customerFromParty(partyId)
    else await api.supplierFromParty(partyId)
    await load()
  }

  async function save(e: React.FormEvent) {
    e.preventDefault(); setSaving(true); setError('')
    try {
      if (tab === 'sales') {
        const f = saleForm
        if (!f.customer_id || !f.item_id) throw new Error('Select customer and Pakki Eint item.')
        const amount = Number(f.quantity) * Number(f.rate)
        await api.createSale({
          customer_id: Number(f.customer_id), sale_date: f.date, sale_type: f.sale_type,
          total_amount: amount.toFixed(2), paid_amount: Number(f.paid || 0).toFixed(2), notes: f.notes || null,
          items: [{ brick_type: items.find(i => i.id === Number(f.item_id))?.name || 'Pakki Eint', inventory_item_id: Number(f.item_id), quantity: f.quantity, rate: f.rate, amount: amount.toFixed(2) }]
        })
      } else {
        const f = purchaseForm
        if (!f.supplier_id || !f.item_id) throw new Error('Select supplier and inventory item.')
        const amount = Number(f.quantity) * Number(f.rate)
        await api.createPurchase({
          supplier_id: Number(f.supplier_id), inventory_item_id: Number(f.item_id), purchase_date: f.date,
          item_description: items.find(i => i.id === Number(f.item_id))?.name || 'Stock',
          quantity: f.quantity, rate: f.rate, total_amount: amount.toFixed(2), paid_amount: Number(f.paid || 0).toFixed(2), notes: f.notes || null
        })
      }
      setModal(false); await load()
    } catch (e: any) { setError(e.message || 'Unable to save transaction') } finally { setSaving(false) }
  }

  const partyName = (id: number, list: { id: number; name: string }[]) => list.find(x => x.id === id)?.name || `#${id}`

  const saleCols: Column<Sale>[] = [
    { key: 'id', header: 'Sale', primary: true, render: x => <b>#{x.id}</b> },
    { key: 'date', header: 'Date', render: x => x.sale_date },
    { key: 'customer', header: 'Customer', render: x => customers.find(c => c.id === x.customer_id)?.name || `Customer #${x.customer_id}` },
    { key: 'total', header: 'Total', align: 'right', render: x => money(x.total_amount) },
    { key: 'paid', header: 'Paid', align: 'right', render: x => money(x.paid_amount) },
    { key: 'balance', header: 'Balance', align: 'right', render: x => <b>{money(Number(x.total_amount) - Number(x.paid_amount))}</b> },
  ]
  const purchaseCols: Column<Purchase>[] = [
    { key: 'id', header: 'Purchase', primary: true, render: x => <b>#{x.id}</b> },
    { key: 'date', header: 'Date', render: x => x.purchase_date },
    { key: 'supplier', header: 'Supplier', render: x => suppliers.find(s => s.id === x.supplier_id)?.name || `Supplier #${x.supplier_id}` },
    { key: 'item', header: 'Item', render: x => x.item_description },
    { key: 'total', header: 'Total', align: 'right', render: x => money(x.total_amount) },
    { key: 'balance', header: 'Balance', align: 'right', render: x => <b>{money(Number(x.total_amount) - Number(x.paid_amount))}</b> },
  ]

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div><h1 className="text-2xl font-bold tracking-tight text-[#18251c]">Sales & Purchases</h1><p className="mt-1 text-sm text-[#657168]">Sell Pakki Eint, buy stock, update inventory and post customer/supplier Khata automatically.</p></div>
        <button onClick={openCreate} className="rounded-xl bg-[#26372b] px-4 py-2.5 text-sm font-semibold text-white">+ New {tab === 'sales' ? 'Sale' : 'Purchase'}</button>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat label="Sales" value={money(totalSales)} />
        <Stat label="Purchases" value={money(totalPurchases)} />
        <Stat label="Receipts" value={money(sales.reduce((a, x) => a + Number(x.paid_amount), 0))} />
        <Stat label="Payments" value={money(purchases.reduce((a, x) => a + Number(x.paid_amount), 0))} />
      </div>

      {error && <div className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}

      <div className="flex gap-2 rounded-xl bg-[#eef3ee] p-1 w-fit">
        <button onClick={() => setTab('sales')} className={`rounded-lg px-4 py-2 text-sm font-semibold ${tab === 'sales' ? 'bg-white shadow-sm text-[#26372b]' : 'text-[#657168]'}`}>Sales</button>
        <button onClick={() => setTab('purchases')} className={`rounded-lg px-4 py-2 text-sm font-semibold ${tab === 'purchases' ? 'bg-white shadow-sm text-[#26372b]' : 'text-[#657168]'}`}>Purchases</button>
      </div>

      <section className="rounded-2xl border border-[#e1e7e2] bg-white shadow-sm overflow-hidden">
        {loading ? <div className="p-10 text-center text-sm text-[#657168]">Loading transactions...</div> : tab === 'sales' ? (
          <DataTable columns={saleCols} rows={sales} rowKey={x => x.id} minWidth={760} empty="No sales recorded yet." />
        ) : (
          <DataTable columns={purchaseCols} rows={purchases} rowKey={x => x.id} minWidth={760} empty="No purchases recorded yet." />
        )}
      </section>

      {modal && (
        <Modal title={`New ${tab === 'sales' ? 'Sale' : 'Purchase'}`} close={() => setModal(false)} wide>
          <form onSubmit={save} className="space-y-4">
            <p className="text-xs text-[#7a857c]">Inventory and accounting entries are created together.</p>
            {tab === 'sales' ? (
              <>
                <Field label="Customer">
                  <select required value={saleForm.customer_id} onChange={e => setSaleForm({ ...saleForm, customer_id: e.target.value })} className="input">
                    <option value="">Select customer</option>
                    {customers.map(c => <option key={c.id} value={c.id}>{c.name}{c.phone ? ` · ${c.phone}` : ''}</option>)}
                  </select>
                  {customerCandidates.length > 0 && <div className="mt-2 text-xs text-[#657168]">Party marked as customer but not activated: {customerCandidates.map(p => <button type="button" key={p.id} onClick={() => ensureParty('customer', p.id)} className="ml-1 font-semibold underline">Activate {p.name}</button>)}</div>}
                </Field>
                <Field label="Sale date"><input required type="date" value={saleForm.date} onChange={e => setSaleForm({ ...saleForm, date: e.target.value })} className="input" /></Field>
                <Field label="Pakki Eint">
                  <select required value={saleForm.item_id} onChange={e => { const i = items.find(x => x.id === Number(e.target.value)); setSaleForm({ ...saleForm, item_id: e.target.value, rate: i?.average_cost || '' }) }} className="input">
                    <option value="">Select item</option>
                    {stockItems.map(i => <option key={i.id} value={i.id}>{i.name} · Stock {qty(i.current_stock)} {i.unit}</option>)}
                  </select>
                </Field>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label="Quantity"><input required min="0.01" step="0.01" type="number" value={saleForm.quantity} onChange={e => setSaleForm({ ...saleForm, quantity: e.target.value })} className="input" /></Field>
                  <Field label="Rate"><input required min="0" step="0.01" type="number" value={saleForm.rate} onChange={e => setSaleForm({ ...saleForm, rate: e.target.value })} className="input" /></Field>
                </div>
                <Field label="Paid now"><input min="0" step="0.01" type="number" value={saleForm.paid} onChange={e => setSaleForm({ ...saleForm, paid: e.target.value })} className="input" /></Field>
                <Field label="Sale type">
                  <select value={saleForm.sale_type} onChange={e => setSaleForm({ ...saleForm, sale_type: e.target.value })} className="input">
                    <option value="cash">Cash</option><option value="credit">Credit</option>
                  </select>
                </Field>
                <Field label="Notes"><textarea value={saleForm.notes} onChange={e => setSaleForm({ ...saleForm, notes: e.target.value })} className="input" rows={2} /></Field>
                <div className="rounded-xl bg-[#f7f9f7] p-3 text-sm">Sale total: <b>PKR {money(Number(saleForm.quantity || 0) * Number(saleForm.rate || 0))}</b></div>
              </>
            ) : (
              <>
                <Field label="Supplier">
                  <select required value={purchaseForm.supplier_id} onChange={e => setPurchaseForm({ ...purchaseForm, supplier_id: e.target.value })} className="input">
                    <option value="">Select supplier</option>
                    {suppliers.map(s => <option key={s.id} value={s.id}>{s.name}{s.phone ? ` · ${s.phone}` : ''}</option>)}
                  </select>
                  {supplierCandidates.length > 0 && <div className="mt-2 text-xs text-[#657168]">Party marked as supplier but not activated: {supplierCandidates.map(p => <button type="button" key={p.id} onClick={() => ensureParty('supplier', p.id)} className="ml-1 font-semibold underline">Activate {p.name}</button>)}</div>}
                </Field>
                <Field label="Purchase date"><input required type="date" value={purchaseForm.date} onChange={e => setPurchaseForm({ ...purchaseForm, date: e.target.value })} className="input" /></Field>
                <Field label="Inventory item">
                  <select required value={purchaseForm.item_id} onChange={e => setPurchaseForm({ ...purchaseForm, item_id: e.target.value })} className="input">
                    <option value="">Select item</option>
                    {items.map(i => <option key={i.id} value={i.id}>{i.name} · {i.unit}</option>)}
                  </select>
                </Field>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label="Quantity"><input required min="0.01" step="0.01" type="number" value={purchaseForm.quantity} onChange={e => setPurchaseForm({ ...purchaseForm, quantity: e.target.value })} className="input" /></Field>
                  <Field label="Rate"><input required min="0" step="0.01" type="number" value={purchaseForm.rate} onChange={e => setPurchaseForm({ ...purchaseForm, rate: e.target.value })} className="input" /></Field>
                </div>
                <Field label="Paid now"><input min="0" step="0.01" type="number" value={purchaseForm.paid} onChange={e => setPurchaseForm({ ...purchaseForm, paid: e.target.value })} className="input" /></Field>
                <Field label="Notes"><textarea value={purchaseForm.notes} onChange={e => setPurchaseForm({ ...purchaseForm, notes: e.target.value })} className="input" rows={2} /></Field>
                <div className="rounded-xl bg-[#f7f9f7] p-3 text-sm">Purchase total: <b>PKR {money(Number(purchaseForm.quantity || 0) * Number(purchaseForm.rate || 0))}</b></div>
              </>
            )}
            <Actions saving={saving} label={tab === 'sales' ? 'Post Sale' : 'Post Purchase'} onCancel={() => setModal(false)} />
          </form>
        </Modal>
      )}
    </div>
  )
}
