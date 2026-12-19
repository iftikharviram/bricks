import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { Company, User, Role, AuditLog } from '../types'
import { DataTable, Column } from '../components/shared'

type Tab = 'company' | 'users' | 'roles' | 'audit'

const auditCols: Column<AuditLog>[] = [
  { key: 'time', header: 'Time', primary: true, render: a => new Date(a.created_at).toLocaleString() },
  { key: 'action', header: 'Action', render: a => a.action },
  { key: 'entity', header: 'Entity', render: a => `${a.entity_type} #${a.entity_id || '—'}` },
  { key: 'details', header: 'Details', render: a => a.details || '—' },
]

export default function Settings() {
  const [tab, setTab] = useState<Tab>('company')
  const [company, setCompany] = useState<Company | null>(null)
  const [users, setUsers] = useState<User[]>([])
  const [roles, setRoles] = useState<Role[]>([])
  const [audit, setAudit] = useState<AuditLog[]>([])
  const [name, setName] = useState('')
  const [msg, setMsg] = useState('')

  async function load() {
    try {
      const c = await api.company()
      setCompany(c)
      setName(c.name)
      if (tab === 'users') setUsers(await api.users())
      if (tab === 'roles') setRoles(await api.roles())
      if (tab === 'audit') setAudit(await api.auditLog())
    } catch (e: any) { setMsg(e.message) }
  }

  useEffect(() => { load() }, [tab])

  async function save() {
    try { await api.updateCompany(name); setMsg('Company updated successfully'); await load() } catch (e: any) { setMsg(e.message) }
  }

  async function role(id: number, role: string) {
    try { await api.updateUserRole(id, role); setMsg('Role updated successfully'); await load() } catch (e: any) { setMsg(e.message) }
  }

  async function deactivate(id: number) {
    if (!window.confirm('Deactivate this user? They will no longer be able to log in.')) return
    try { await api.deactivateUser(id); setMsg('User deactivated'); await load() } catch (e: any) { setMsg(e.message) }
  }

  const tabs: [Tab, string][] = [['company', 'Company'], ['users', 'Users'], ['roles', 'Roles'], ['audit', 'Audit Log']]

  const userCols: Column<User>[] = [
    { key: 'user', header: 'User', primary: true, render: u => u.full_name },
    { key: 'username', header: 'Username', render: u => u.username },
    { key: 'role', header: 'Role', render: u => u.role },
    {
      key: 'actions', header: 'Action', actions: true, render: u => (
        <>
          <select className="min-w-0 flex-1 rounded-lg border p-2.5 text-sm sm:flex-none" value={u.role} onChange={e => role(u.membership_id, e.target.value)}>
            {['owner', 'admin', 'accountant', 'manager', 'clerk', 'cashier', 'hr', 'production', 'viewer'].map(r => <option key={r}>{r}</option>)}
          </select>
          <button onClick={() => deactivate(u.membership_id)} className="whitespace-nowrap rounded-lg border border-red-200 px-3 py-2.5 text-xs font-bold text-red-700 hover:bg-red-50">Deactivate</button>
        </>
      ),
    },
  ]

  return (
    <div className="space-y-5">
      <div>
        <p className="text-xs uppercase tracking-widest text-[#7b877f]">Administration</p>
        <h1 className="mt-1 text-2xl font-extrabold text-[#203127]">Company & Users</h1>
        <p className="mt-1 text-sm text-[#718078]">Manage company settings, users, roles and audit history.</p>
      </div>

      <div className="flex flex-wrap gap-2">
        {tabs.map(([k, l]) => (
          <button key={k} onClick={() => setTab(k)} className={`rounded-xl px-4 py-2 text-sm font-bold ${tab === k ? 'bg-[#203127] text-white' : 'border border-[#dfe6df] bg-white text-[#53625a]'}`}>{l}</button>
        ))}
      </div>

      {msg && <div className="rounded-xl border border-[#dce8d5] bg-[#f5faef] p-3 text-sm text-[#47613f]">{msg}</div>}

      {tab === 'company' && (
        <div className="max-w-xl rounded-2xl border border-[#e2e8e2] bg-white p-5 shadow-sm">
          <h2 className="font-extrabold">Company profile</h2>
          <label className="mt-4 block text-xs font-bold text-[#6e7b73]">Company name</label>
          <input className="mt-1 w-full rounded-xl border border-[#d9e1da] px-3 py-2.5" value={name} onChange={e => setName(e.target.value)} />
          <div className="mt-4 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
            <div className="rounded-xl bg-[#f6f8f5] p-3"><span className="block text-xs text-[#7a857e]">Slug</span><b>{company?.slug || '—'}</b></div>
            <div className="rounded-xl bg-[#f6f8f5] p-3"><span className="block text-xs text-[#7a857e]">Billing</span><b>Fixed monthly company fee</b></div>
          </div>
          <button onClick={save} className="mt-5 rounded-xl bg-[#203127] px-4 py-2.5 text-sm font-bold text-white">Save changes</button>
        </div>
      )}

      {tab === 'users' && (
        <div className="overflow-hidden rounded-2xl border border-[#e2e8e2] bg-white">
          <DataTable
            columns={userCols}
            rows={users}
            rowKey={u => u.membership_id}
            minWidth={640}
            empty="No users found."
          />
        </div>
      )}

      {tab === 'roles' && (
        <div className="grid gap-3 md:grid-cols-2">
          {roles.map(r => (
            <div key={r.id} className="rounded-2xl border border-[#e2e8e2] bg-white p-4">
              <div className="flex justify-between">
                <h3 className="font-extrabold">{r.name}</h3>
                <span className="text-xs text-[#7a857e]">{r.is_system ? 'System' : 'Custom'}</span>
              </div>
              <p className="mt-2 text-xs text-[#6e7b73]">{r.permissions?.length || 0} permissions</p>
              <div className="mt-3 flex flex-wrap gap-1">
                {(r.permissions || []).map((p: string) => <span key={p} className="rounded-md bg-[#f1f5ef] px-2 py-1 text-[10px]">{p}</span>)}
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === 'audit' && (
        <div className="rounded-2xl border border-[#e2e8e2] bg-white">
          <DataTable columns={auditCols} rows={audit} rowKey={a => a.id} minWidth={700} dense empty="No audit entries found." />
        </div>
      )}
    </div>
  )
}
