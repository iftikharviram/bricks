import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { Employee, Party, PayrollRecord } from '../types'
import { today } from '../lib/helpers'
import { Header, Input, Select, DataTable, Column } from '../components/shared'

export default function Payroll() {
  const [employees, setEmployees] = useState<Employee[]>([])
  const [parties, setParties] = useState<Party[]>([])
  const [history, setHistory] = useState<PayrollRecord[]>([])
  const [form, setForm] = useState({ employee_id: '', party_id: '', payroll_month: today().slice(0, 7) + '-01', salary: '', description: '' })
  const [empForm, setEmpForm] = useState({ party_id: '', designation: '', joining_date: '' })
  const [msg, setMsg] = useState('')

  async function load() {
    try {
      const [e, p, h] = await Promise.all([api.employees(), api.parties(), api.payrollHistory()])
      setEmployees(e)
      setParties(p)
      setHistory(h)
    } catch (e: any) { setMsg(e.message) }
  }

  useEffect(() => { load() }, [])

  async function addEmployee(e: React.FormEvent) {
    e.preventDefault()
    try {
      await api.createEmployee({ ...empForm, party_id: Number(empForm.party_id), joining_date: empForm.joining_date || null })
      setMsg('Employee added.')
      setEmpForm({ party_id: '', designation: '', joining_date: '' })
      load()
    } catch (e: any) { setMsg(e.message) }
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setMsg('')
    try {
      await api.processPayroll({ ...form, employee_id: Number(form.employee_id), party_id: Number(form.party_id) })
      setMsg('Payroll posted successfully.')
      setForm({ ...form, salary: '', description: '' })
      load()
    } catch (e: any) { setMsg(e.message) }
  }

  const payrollCols: Column<PayrollRecord>[] = [
    { key: 'month', header: 'Month', primary: true, render: r => r.payroll_month?.slice(0, 7) },
    { key: 'employee', header: 'Employee', render: r => `#${r.employee_id}` },
    { key: 'salary', header: 'Salary', align: 'right', render: r => `PKR ${Number(r.salary).toLocaleString()}` },
  ]

  return (
    <div className="space-y-4">
      <Header eyebrow="HR & PAYROLL" title="Payroll" text="Monthly employee salaries and payable balances." />
      <div className="grid gap-4 lg:grid-cols-3">
        <form onSubmit={addEmployee} className="card p-5 space-y-3">
          <span className="eyebrow">ADD EMPLOYEE</span>
          <Select label="Party" value={empForm.party_id} onChange={v => setEmpForm({ ...empForm, party_id: v })} options={parties.map(x => ({ value: String(x.id), label: x.name }))} />
          <Input label="Designation" value={empForm.designation} onChange={v => setEmpForm({ ...empForm, designation: v })} />
          <Input label="Joining date" type="date" value={empForm.joining_date} onChange={v => setEmpForm({ ...empForm, joining_date: v })} required={false} />
          <button className="btn-secondary w-full">Add Employee</button>
        </form>

        <form onSubmit={submit} className="card p-5 space-y-3">
          <span className="eyebrow">PROCESS MONTH</span>
          <Select
            label="Employee"
            value={form.employee_id}
            onChange={v => {
              const x = employees.find(e => String(e.id) === v)
              setForm({ ...form, employee_id: v, party_id: x?.party_id ? String(x.party_id) : '' })
            }}
            options={employees.map(x => ({ value: String(x.id), label: `Employee #${x.id} — ${x.designation}` }))}
          />
          <Select label="Party" value={form.party_id} onChange={v => setForm({ ...form, party_id: v })} options={parties.map(x => ({ value: String(x.id), label: x.name }))} />
          <Input label="Month" type="date" value={form.payroll_month} onChange={v => setForm({ ...form, payroll_month: v })} />
          <Input label="Salary (PKR)" type="number" value={form.salary} onChange={v => setForm({ ...form, salary: v })} />
          <Input label="Description" value={form.description} onChange={v => setForm({ ...form, description: v })} required={false} />
          <button className="btn-primary w-full">Post Monthly Salary</button>
          {msg && <p className="text-xs text-[#5c6b61]">{msg}</p>}
        </form>

        <div className="card p-5">
          <span className="eyebrow">PAYROLL HISTORY</span>
          <div className="mt-3">
            <DataTable
              dense
              columns={payrollCols}
              rows={history}
              rowKey={r => r.id}
              empty="No payroll history."
            />
          </div>
        </div>
      </div>
    </div>
  )
}
