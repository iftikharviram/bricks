import { useEffect, useMemo, useState } from 'react'
import { api } from '../lib/api'
import { Party, Khata } from '../types'
import { money, roleLabel } from '../lib/helpers'
import { useDebouncedValue } from '../components/shared'
import { Field, Modal, Actions, Pagination, DataTable, Column } from '../components/shared'

const roleOptions = [
  { value: 'customer', label: 'Customer' },
  { value: 'supplier', label: 'Supplier' },
  { value: 'labour', label: 'Labour' },
  { value: 'jamadaar', label: 'Jamadaar' },
  { value: 'general', label: 'General' },
]

export default function Parties() {
  const [parties, setParties] = useState<Party[]>([])
  const [search, setSearch] = useState('')
  const [role, setRole] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [modal, setModal] = useState(false)
  const [editing, setEditing] = useState<Party | null>(null)
  const [khata, setKhata] = useState<Khata | null>(null)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState({ name: '', phone: '', address: '', role: 'customer' })

  const debouncedSearch = useDebouncedValue(search, 250)
  const [page, setPage] = useState(1)
  const perPage = 20

  async function load() {
    setLoading(true); setError('')
    try { setParties(await api.parties(debouncedSearch, role)) } catch (e: any) { setError(e.message || 'Unable to load parties') } finally { setLoading(false) }
  }
  useEffect(() => { setPage(1) }, [debouncedSearch, role])
  useEffect(() => { load() }, [debouncedSearch, role])
  useEffect(() => {
    if (!khata) return
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') setKhata(null) }
    window.addEventListener('keydown', onKey)
    return () => { document.body.style.overflow = prev; window.removeEventListener('keydown', onKey) }
  }, [khata])

  const stats = useMemo(() => ({
    total: parties.length,
    customers: parties.filter(p => p.roles.includes('customer')).length,
    suppliers: parties.filter(p => p.roles.includes('supplier')).length,
    labour: parties.filter(p => p.roles.includes('labour')).length,
  }), [parties])

  function openNew() { setEditing(null); setForm({ name: '', phone: '', address: '', role: 'customer' }); setModal(true) }
  function openEdit(p: Party) { setEditing(p); setForm({ name: p.name, phone: p.phone || '', address: p.address || '', role: p.roles.find(r => r !== 'general') || 'customer' }); setModal(true) }

  async function save(e: React.FormEvent) {
    e.preventDefault(); if (!form.name.trim()) return
    setSaving(true); setError('')
    try {
      let party: Party
      if (editing) party = await api.updateParty(editing.id, { name: form.name.trim(), phone: form.phone.trim() || null, address: form.address.trim() || null })
      else party = await api.createParty({ name: form.name.trim(), phone: form.phone.trim() || null, address: form.address.trim() || null })
      if (!editing || !editing.roles.includes(form.role)) await api.addPartyRole(party.id, form.role)
      setModal(false); await load()
    } catch (e: any) { setError(e.message || 'Unable to save party') } finally { setSaving(false) }
  }

  async function viewKhata(p: Party) {
    try { setKhata(await api.partyKhata(p.id)) } catch (e: any) { setError(e.message || 'Unable to load khata') }
  }

  const cols: Column<Party>[] = [
    { key: 'name', header: 'Party', primary: true, render: p => (<><div className="font-semibold text-[#26372b]">{p.name}</div><div className="text-xs text-[#89938b]">#{p.id}</div></>) },
    { key: 'phone', header: 'Phone', render: p => <span className="text-[#5e6a61]">{p.phone || '—'}</span> },
    { key: 'roles', header: 'Role', render: p => <div className="flex flex-wrap gap-1.5">{p.roles.map(r => <span key={r} className="rounded-full bg-[#eef3ee] px-2.5 py-1 text-xs font-medium text-[#3d5142]">{roleLabel(r)}</span>)}</div> },
    { key: 'actions', header: 'Actions', align: 'right', actions: true, render: p => (<><button onClick={() => viewKhata(p)} className="whitespace-nowrap rounded-lg border border-[#d9e0da] px-3 py-1.5 text-xs font-semibold text-[#26372b] hover:bg-[#f5f7f5]">Khata</button><button onClick={() => openEdit(p)} className="whitespace-nowrap rounded-lg border border-[#d9e0da] px-3 py-1.5 text-xs font-semibold text-[#26372b] hover:bg-[#f5f7f5]">Edit</button></>) },
  ]

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div><h1 className="text-2xl font-bold tracking-tight text-[#18251c]">Parties & Khata</h1><p className="mt-1 text-sm text-[#657168]">Customers, suppliers and other parties with their traditional Naam / Jama ledger.</p></div>
        <button onClick={openNew} className="rounded-xl bg-[#26372b] px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-[#1d2b21]">+ New Party</button>
      </div>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {[['Total Parties', stats.total], ['Customers', stats.customers], ['Suppliers', stats.suppliers], ['Labour Parties', stats.labour]].map(([label, value]) => (
          <div key={String(label)} className="rounded-2xl border border-[#e1e7e2] bg-white p-4 shadow-sm">
            <div className="text-xs font-semibold uppercase tracking-wide text-[#7a857c]">{label}</div>
            <div className="mt-1 text-2xl font-bold text-[#18251c]">{value}</div>
          </div>
        ))}
      </div>

      <div className="rounded-2xl border border-[#e1e7e2] bg-white shadow-sm">
        <div className="flex flex-col gap-3 border-b border-[#edf0ed] p-4 md:flex-row">
          <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search name or phone…" className="w-full rounded-xl border border-[#d9e0da] px-3.5 py-2.5 text-[16px] outline-none focus:border-[#26372b] md:max-w-sm md:text-sm" />
          <select value={role} onChange={e => setRole(e.target.value)} className="rounded-xl border border-[#d9e0da] bg-white px-3.5 py-2.5 text-sm outline-none focus:border-[#26372b]">
            <option value="">All roles</option>
            {roleOptions.map(r => <option key={r.value} value={r.value}>{r.label}</option>)}
          </select>
        </div>
        {error && <div className="mx-4 mt-4 rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>}
        {loading ? <div className="p-10 text-center text-sm text-[#657168]">Loading parties…</div> : parties.length === 0 ? (
          <div className="p-10 text-center"><div className="text-base font-semibold text-[#26372b]">No parties found</div><div className="mt-1 text-sm text-[#7a857c]">Create your first customer, supplier or labour party.</div></div>
        ) : (
          <>
            <DataTable columns={cols} rows={parties.slice((page - 1) * perPage, page * perPage)} rowKey={p => p.id} minWidth={760} empty="No parties found." />
            <Pagination page={page} total={parties.length} perPage={perPage} onChange={setPage} />
          </>
        )}
      </div>

      {modal && (
        <Modal title={editing ? 'Edit Party' : 'New Party'} close={() => setModal(false)}>
          <form onSubmit={save} className="space-y-4">
            <Field label="Name"><input required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} className="input" /></Field>
            <Field label="Phone"><input value={form.phone} onChange={e => setForm({ ...form, phone: e.target.value })} className="input" /></Field>
            <Field label="Address"><textarea value={form.address} onChange={e => setForm({ ...form, address: e.target.value })} rows={2} className="input" /></Field>
            <Field label="Primary role">
              <select value={form.role} onChange={e => setForm({ ...form, role: e.target.value })} className="input">
                {roleOptions.map(r => <option key={r.value} value={r.value}>{r.label}</option>)}
              </select>
            </Field>
            <Actions saving={saving} label={editing ? 'Update Party' : 'Create Party'} onCancel={() => setModal(false)} />
          </form>
        </Modal>
      )}

      {khata && (
        <div className="fixed inset-0 z-50 bg-black/40 p-0 sm:p-8">
          <div className="mx-auto flex h-full max-w-5xl flex-col rounded-none bg-white shadow-xl sm:rounded-2xl">
            <div className="flex items-center justify-between border-b border-[#edf0ed] p-4">
              <div><h2 className="text-lg font-bold text-[#18251c]">{khata.party_name} — Khata</h2><p className="text-xs text-[#7a857c]">Traditional register: Date · Detail · Naam · Jama · Baaqi</p></div>
              <button onClick={() => setKhata(null)} aria-label="Close" className="grid h-10 w-10 shrink-0 place-items-center rounded-lg text-xl text-[#7a857c] hover:bg-[#f5f7f5]">×</button>
            </div>
            <div className="flex-1 overflow-auto">
              <DataTable
                sticky
                minWidth={650}
                columns={[
                  { key: 'date', header: 'Date', primary: true, render: e => <b className="whitespace-nowrap">{e.date}</b> },
                  { key: 'detail', header: 'Detail', render: e => e.description },
                  { key: 'naam', header: 'Naam', align: 'right', render: e => Number(e.naam) ? money(e.naam) : '—' },
                  { key: 'jama', header: 'Jama', align: 'right', render: e => Number(e.jama) ? money(e.jama) : '—' },
                  { key: 'baaqi', header: 'Baaqi', align: 'right', render: e => <b>{money(e.baaqi)}</b> },
                ]}
                rows={khata.entries}
                rowKey={e => khata.entries.indexOf(e)}
                empty="No khata entries yet."
              />
            </div>
            <div className="border-t border-[#edf0ed] p-4 text-right">
              <span className="text-sm text-[#657168]">Closing Baaqi: </span>
              <span className="text-lg font-bold text-[#26372b]">{money(khata.closing_balance)}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
