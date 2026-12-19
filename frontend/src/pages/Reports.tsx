import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { TrialBalance, TrialBalanceEntry, ProfitLoss, BalanceSheet, GeneralLedgerEntry, Account, PartyMinimal } from '../types'
import { money } from '../lib/helpers'
import { Header, Metric, Pagination, DataTable, Column } from '../components/shared'

type ReportData = TrialBalance | ProfitLoss | BalanceSheet | null

const trialCols: Column<TrialBalanceEntry>[] = [
  { key: 'account', header: 'Account', primary: true, render: r => `${r.account_code} — ${r.account_name}` },
  { key: 'debit', header: 'Debit', align: 'right', render: r => Number(r.debit) ? money(r.debit) : '—' },
  { key: 'credit', header: 'Credit', align: 'right', render: r => Number(r.credit) ? money(r.credit) : '—' },
]

const ledgerCols: Column<GeneralLedgerEntry>[] = [
  { key: 'date', header: 'Date', render: r => r.entry_date },
  { key: 'voucher', header: 'Voucher', render: r => <b>{r.entry_number}</b> },
  { key: 'description', header: 'Description', primary: true, render: r => r.description },
  { key: 'debit', header: 'Debit', align: 'right', render: r => Number(r.debit) ? money(r.debit) : '—' },
  { key: 'credit', header: 'Credit', align: 'right', render: r => Number(r.credit) ? money(r.credit) : '—' },
  { key: 'balance', header: 'Balance', align: 'right', render: r => <b>{money(r.balance)}</b> },
]

export default function Reports() {
  const [tab, setTab] = useState<'profit' | 'balance' | 'trial' | 'ledger'>('profit')
  const [data, setData] = useState<ReportData>(null)
  const [ledgerData, setLedgerData] = useState<GeneralLedgerEntry[]>([])
  const [accounts, setAccounts] = useState<Account[]>([])
  const [parties, setParties] = useState<PartyMinimal[]>([])
  const [accountId, setAccountId] = useState('')
  const [partyId, setPartyId] = useState('')
  const [date, setDate] = useState(new Date().toISOString().slice(0, 10))
  const [fromDate, setFromDate] = useState('')
  const [msg, setMsg] = useState('')
  const [page, setPage] = useState(1)
  const perPage = 25

  async function run() {
    try {
      setMsg(''); setPage(1)
      if (tab === 'profit') setData(await api.profitLoss(undefined, date))
      else if (tab === 'balance') setData(await api.balanceSheet(date))
      else if (tab === 'trial') setData(await api.trialBalance(fromDate || undefined, date))
      else {
        setData(null)
        setLedgerData(await api.generalLedger(
          accountId ? Number(accountId) : undefined,
          partyId ? Number(partyId) : undefined,
          fromDate || undefined,
          date || undefined
        ))
      }
    } catch (e: any) { setMsg(e.message) }
  }

  useEffect(() => {
    if (tab === 'ledger') {
      Promise.all([api.accounts(), api.parties()]).then(([a, p]) => { setAccounts(a); setParties(p) }).catch(() => {})
    }
  }, [tab])

  const ledgerPage = ledgerData.slice((page - 1) * perPage, page * perPage)

  return (
    <div className="space-y-4">
      <Header eyebrow="MANAGEMENT REPORTS" title="Reports" text="Financial reports generated from the accounting journal." />
      <div className="card flex flex-col gap-3 p-4 md:flex-row md:items-end">
        <label className="text-xs font-medium">
          Report
          <select className="input" value={tab} onChange={e => { setTab(e.target.value as any); setData(null); setLedgerData([]) }}>
            <option value="profit">Profit & Loss</option>
            <option value="balance">Balance Sheet</option>
            <option value="trial">Trial Balance</option>
            <option value="ledger">General Ledger</option>
          </select>
        </label>
        {tab === 'ledger' && (
          <>
            <label className="text-xs font-medium">
              Account
              <select className="input" value={accountId} onChange={e => setAccountId(e.target.value)}>
                <option value="">All accounts</option>
                {accounts.map(a => <option key={a.id} value={a.id}>{a.code} — {a.name}</option>)}
              </select>
            </label>
            <label className="text-xs font-medium">
              Party
              <select className="input" value={partyId} onChange={e => setPartyId(e.target.value)}>
                <option value="">All parties</option>
                {parties.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
            </label>
          </>
        )}
        {(tab === 'trial' || tab === 'ledger') && (
          <label className="text-xs font-medium">
            From date
            <input className="input" type="date" value={fromDate} onChange={e => setFromDate(e.target.value)} />
          </label>
        )}
        <label className="text-xs font-medium">
          {tab === 'ledger' ? 'To date' : 'As of / End date'}
          <input className="input" type="date" value={date} onChange={e => setDate(e.target.value)} />
        </label>
        <button className="btn-primary" onClick={run}>Generate</button>
      </div>
      {msg && <p className="text-xs text-[#6b776f]">{msg}</p>}

      {data && tab === 'profit' && 'total_revenue' in data && (
        <div className="grid gap-3 md:grid-cols-3">
          <Metric label="Revenue" value={(data as ProfitLoss).total_revenue} />
          <Metric label="Expenses" value={(data as ProfitLoss).total_expenses} />
          <Metric label="Net Profit" value={(data as ProfitLoss).net_profit} />
        </div>
      )}

      {data && tab === 'balance' && 'total_assets' in data && (
        <div className="grid gap-3 md:grid-cols-3">
          <Metric label="Assets" value={(data as BalanceSheet).total_assets} />
          <Metric label="Liabilities" value={(data as BalanceSheet).total_liabilities} />
          <Metric label="Equity" value={(data as BalanceSheet).total_equity} />
        </div>
      )}

      {data && tab === 'trial' && 'entries' in data && (
        <div className="card p-5">
          <div className="flex justify-between text-sm font-semibold">
            <span>Trial Balance</span>
            <span>{(data as TrialBalance).is_balanced ? 'Balanced ✓' : 'Not balanced'}</span>
          </div>
          <div className="mt-3">
            <DataTable
              columns={trialCols}
              rows={(data as TrialBalance).entries}
              rowKey={r => `${r.account_code}-${r.account_name}`}
              dense
            />
          </div>
        </div>
      )}

      {tab === 'ledger' && ledgerData.length > 0 && (
        <div className="card overflow-hidden">
          <div className="p-5">
            <DataTable columns={ledgerCols} rows={ledgerPage} rowKey={r => r.id} minWidth={680} dense />
          </div>
          <Pagination page={page} total={ledgerData.length} perPage={perPage} onChange={setPage} />
        </div>
      )}

      {tab === 'ledger' && ledgerData.length === 0 && !msg && (
        <div className="card p-10 text-center text-sm text-[#657168]">Select filters and click Generate to view the general ledger.</div>
      )}
    </div>
  )
}
