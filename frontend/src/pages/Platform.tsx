import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { PlatformTenant } from '../types'
import { DataTable, Column, Modal, Actions, Field, Stat } from '../components/shared'
import { money } from '../lib/helpers'

type Created = { company_name: string; slug: string; username: string; password: string }

const emptyForm = { company_name: '', slug: '', username: '', password: '', full_name: '' }

export default function Platform() {
  const [rows, setRows] = useState<PlatformTenant[]>([])
  const [msg, setMsg] = useState('')
  const [loading, setLoading] = useState(true)
  const [modal, setModal] = useState(false)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [created, setCreated] = useState<Created | null>(null)
  const [billing, setBilling] = useState<PlatformTenant | null>(null)
  const [fee, setFee] = useState('0')

  async function load() {
    try { setRows(await api.platformTenants()) }
    catch (e: any) { setMsg(e.message) }
    finally { setLoading(false) }
  }
  useEffect(() => { load() }, [])

  async function create(e: React.FormEvent) {
    e.preventDefault()
    setSaving(true); setMsg('')
    try {
      await api.createTenant({
        company_name: form.company_name.trim(),
        slug: form.slug.trim().toLowerCase(),
        username: form.username.trim(),
        password: form.password,
        full_name: form.full_name.trim(),
      })
      setCreated({ company_name: form.company_name.trim(), slug: form.slug.trim().toLowerCase(), username: form.username.trim(), password: form.password })
      setForm(emptyForm)
      setModal(false)
      await load()
    } catch (err) { setMsg(err instanceof Error ? err.message : 'Could not create company') }
    finally { setSaving(false) }
  }

  async function toggle(t: PlatformTenant) {
    if (t.is_active && !window.confirm(`Suspend "${t.name}"? Its users will no longer be able to sign in.`)) return
    setMsg('')
    try {
      if (t.is_active) await api.suspendTenant(t.id)
      else await api.activateTenant(t.id)
      setMsg(`${t.name} ${t.is_active ? 'suspended' : 'activated'}`)
      await load()
    } catch (err) { setMsg(err instanceof Error ? err.message : 'Action failed') }
  }

  async function saveBilling(e: React.FormEvent) {
    e.preventDefault()
    if (!billing) return
    setSaving(true); setMsg('')
    try {
      await api.updateBilling(billing.id, { monthly_fee: Number(fee) })
      setMsg(`Billing updated for ${billing.name}`)
      setBilling(null)
      await load()
    } catch (err) { setMsg(err instanceof Error ? err.message : 'Update failed') }
    finally { setSaving(false) }
  }

  const active = rows.filter(r => r.is_active).length
  const mrr = rows.reduce((sum, r) => sum + (r.is_active ? Number(r.monthly_fee) : 0), 0)

  const cols: Column<PlatformTenant>[] = [
    {
      key: 'company', header: 'Company', primary: true,
      render: t => (
        <div>
          <span>{t.name}</span>
          <span className="mt-0.5 block text-xs font-normal text-[#7a857c]">{t.slug}</span>
        </div>
      ),
    },
    {
      key: 'status', header: 'Status',
      render: t => (
        <span className={`inline-block rounded-full px-2.5 py-1 text-[11px] font-bold ${t.is_active ? 'bg-[#eaf7e4] text-[#3f7a2e]' : 'bg-[#fdeaea] text-[#b4433a]'}`}>
          {t.is_active ? 'Active' : 'Suspended'}
        </span>
      ),
    },
    {
      key: 'subscription', header: 'Subscription',
      render: t => t.subscription_status
        ? <span className="text-xs font-semibold capitalize text-[#536159]">{t.subscription_status}</span>
        : <span className="text-xs text-[#9aa39d]">none</span>,
    },
    { key: 'fee', header: 'Monthly fee', align: 'right', render: t => <span className="whitespace-nowrap text-xs font-bold">{t.currency} {money(t.monthly_fee)}</span> },
    { key: 'billing', header: 'Next billing', hideOnMobile: true, render: t => <span className="whitespace-nowrap text-xs">{t.next_billing_date || '—'}</span> },
    {
      key: 'actions', header: 'Action', actions: true,
      render: t => (
        <>
          <button onClick={() => { setBilling(t); setFee(String(Number(t.monthly_fee))) }} className="whitespace-nowrap rounded-lg border border-[#d9e0da] px-3 py-2.5 text-xs font-bold text-[#4a5a50] hover:bg-[#f5f7f5]">Billing</button>
          <button
            onClick={() => toggle(t)}
            className={`whitespace-nowrap rounded-lg border px-3 py-2.5 text-xs font-bold ${t.is_active ? 'border-red-200 text-red-700 hover:bg-red-50' : 'border-[#cde8bd] text-[#3f7a2e] hover:bg-[#f0faea]'}`}
          >
            {t.is_active ? 'Suspend' : 'Activate'}
          </button>
        </>
      ),
    },
  ]

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-xs uppercase tracking-widest text-[#7b877f]">SaaS Platform</p>
          <h1 className="mt-1 text-2xl font-extrabold text-[#203127]">Platform Admin</h1>
          <p className="mt-1 text-sm text-[#718078]">Create brick companies, manage their subscriptions and billing.</p>
        </div>
        <button onClick={() => { setForm(emptyForm); setModal(true) }} className="rounded-xl bg-[#203127] px-4 py-2.5 text-sm font-bold text-white">+ New company</button>
      </div>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Total companies" value={rows.length} />
        <Stat label="Active" value={active} />
        <Stat label="Suspended" value={rows.length - active} />
        <Stat label="Monthly revenue" value={`PKR ${money(mrr)}`} />
      </div>

      {msg && <div className="rounded-xl border border-[#dce8d5] bg-[#f5faef] p-3 text-sm text-[#47613f]">{msg}</div>}

      {created && (
        <div className="rounded-2xl border border-[#cde8bd] bg-[#f4fbef] p-4">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="font-extrabold text-[#2f5a22]">Company created: {created.company_name}</h2>
              <p className="mt-1 text-xs text-[#5b7a50]">Share these sign-in credentials with the company owner:</p>
              <div className="mt-3 grid grid-cols-1 gap-2 text-sm sm:grid-cols-3">
                <div className="rounded-xl bg-white p-3"><span className="block text-[10px] uppercase tracking-wide text-[#7a857c]">Company slug</span><b>{created.slug}</b></div>
                <div className="rounded-xl bg-white p-3"><span className="block text-[10px] uppercase tracking-wide text-[#7a857c]">Username</span><b>{created.username}</b></div>
                <div className="rounded-xl bg-white p-3"><span className="block text-[10px] uppercase tracking-wide text-[#7a857c]">Password</span><b className="break-all">{created.password}</b></div>
              </div>
            </div>
            <button onClick={() => setCreated(null)} aria-label="Dismiss" className="grid h-8 w-8 shrink-0 place-items-center rounded-lg text-lg text-[#7a857c] hover:bg-[#e9f4e2]">×</button>
          </div>
        </div>
      )}

      <div className="overflow-hidden rounded-2xl border border-[#e2e8e2] bg-white">
        {loading
          ? <div className="grid min-h-[200px] place-items-center gap-2 text-xs text-[#657168]"><div className="h-6 w-6 animate-spin rounded-full border-[3px] border-[#dce4dc] border-t-[#26372b]" /><span>Loading companies…</span></div>
          : <DataTable columns={cols} rows={rows} rowKey={t => t.id} minWidth={760} empty="No companies yet. Create your first brick company." />}
      </div>

      {modal && (
        <Modal title="New brick company" close={() => setModal(false)}>
          <form onSubmit={create} className="space-y-4">
            <Field label="Company name">
              <input required className="input" value={form.company_name} placeholder="Khan Brick Kiln"
                onChange={e => {
                  const name = e.target.value
                  const slug = name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 80)
                  setForm(f => ({ ...f, company_name: name, slug: f.slug === f.company_name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') || !f.slug ? slug : f.slug }))
                }} />
            </Field>
            <Field label="Company slug">
              <input required className="input" value={form.slug} placeholder="khanbricks" pattern="^[a-z0-9][a-z0-9-]+[a-z0-9]$" title="Lowercase letters, numbers and hyphens (min 3 chars)" onChange={e => setForm({ ...form, slug: e.target.value.toLowerCase() })} />
            </Field>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Field label="Owner username">
                <input required minLength={3} className="input" value={form.username} placeholder="khanowner" onChange={e => setForm({ ...form, username: e.target.value })} />
              </Field>
              <Field label="Owner full name">
                <input required className="input" value={form.full_name} placeholder="Khan Owner" onChange={e => setForm({ ...form, full_name: e.target.value })} />
              </Field>
            </div>
            <Field label="Owner password">
              <input required type="password" minLength={10} className="input" value={form.password} placeholder="At least 10 characters" onChange={e => setForm({ ...form, password: e.target.value })} />
            </Field>
            <p className="text-xs text-[#7a857c]">The new company gets all ERP features, 9 roles, a full chart of accounts and a trial subscription automatically.</p>
            <Actions saving={saving} label="Create company" onCancel={() => setModal(false)} />
          </form>
        </Modal>
      )}

      {billing && (
        <Modal title={`Billing — ${billing.name}`} close={() => setBilling(null)}>
          <form onSubmit={saveBilling} className="space-y-4">
            <div className="rounded-xl bg-[#f6f8f5] p-3 text-xs text-[#5f6d64]">
              Billing model: <b>fixed monthly company fee</b> · currently <b>{billing.currency} {money(billing.monthly_fee)}</b>
              {billing.next_billing_date && <> · next billing <b>{billing.next_billing_date}</b></>}
            </div>
            <Field label="Monthly fee">
              <input required type="number" min={0} step="0.01" className="input" value={fee} onChange={e => setFee(e.target.value)} />
            </Field>
            <Actions saving={saving} label="Save billing" onCancel={() => setBilling(null)} />
          </form>
        </Modal>
      )}
    </div>
  )
}
