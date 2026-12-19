import { Dashboard as D } from '../types'
import { money } from '../lib/helpers'

function Stat({ label, value, note }: { label: string; value: string | number; note: string }) {
  return (
    <div className="card p-4 md:p-[17px_18px]">
      <span className="block text-[10px] text-[#77837c]">{label}</span>
      <strong className="my-1.5 block text-lg tracking-tight md:text-[23px]">{value}</strong>
      <small className="block text-[10px] text-[#77837c]">{note}</small>
    </div>
  )
}

function Mini({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex items-center justify-between rounded-[10px] bg-[#f6f8f6] p-[15px]">
      <span className="text-[11px] text-[#69766e]">{label}</span>
      <b className="text-lg">{value}</b>
    </div>
  )
}

export default function Dashboard({ data }: { data: D }) {
  return (
    <div className="space-y-3.5">
      <section className="relative flex flex-col justify-between gap-5 overflow-hidden rounded-[18px] bg-[#19231d] p-6 text-white md:flex-row md:items-start md:p-7">
        <div className="relative z-10">
          <span className="eyebrow text-[#9dab9f]">BUSINESS OVERVIEW</span>
          <h2 className="my-1.5 text-[25px] font-semibold tracking-tight md:text-[28px]">{data.company?.name || 'Your Company'}</h2>
          <p className="max-w-xl text-xs leading-5 text-[#aebbb2]">Here is today's operating snapshot. Keep your production and accounts moving.</p>
        </div>
        <div className="relative z-10 flex items-center gap-2 rounded-full border border-[#3b493f] bg-[#253229] px-3 py-2 text-[10px] text-[#d8e2dc]">
          <span className="h-2 w-2 rounded-full bg-[#bce84e]" />All ERP features enabled
        </div>
      </section>

      <section className="grid grid-cols-2 gap-2.5 md:grid-cols-4 md:gap-[13px]">
        <Stat label="Sales today" value={`PKR ${money(data.today.sales)}`} note="Today's recorded sales" />
        <Stat label="Expenses today" value={`PKR ${money(data.today.expenses)}`} note="Today's recorded expenses" />
        <Stat label="Open production" value={data.counts.open_production_circles} note="Circles currently open" />
        <Stat label="Inventory items" value={data.counts.inventory_items} note="Active stock items" />
      </section>

      <section className="grid gap-3.5 lg:grid-cols-[1.6fr_1fr]">
        <div className="card p-5">
          <span className="eyebrow">OPERATIONS</span>
          <h3 className="mt-1 text-[15px] font-semibold">Company at a glance</h3>
          <div className="mt-[17px] grid grid-cols-1 gap-2 sm:grid-cols-2">
            <Mini label="Parties" value={data.counts.parties} />
            <Mini label="Labourers" value={data.counts.labourers} />
            <Mini label="Employees" value={data.counts.employees} />
            <Mini label="Open circles" value={data.counts.open_production_circles} />
          </div>
        </div>
        <div className="card flex flex-col p-5">
          <span className="eyebrow">QUICK ACTIONS</span>
          <h3 className="mt-1 text-[15px] font-semibold">Common tasks</h3>
          <button className="mt-4 w-full rounded-xl bg-[#26372b] px-4 py-3 text-left text-sm font-semibold text-white hover:bg-[#1d2b21]">Record a new sale</button>
          <button className="mt-2 w-full rounded-xl border border-[#dfe5e0] bg-white px-4 py-3 text-left text-sm font-semibold text-[#35443b] hover:bg-[#f5f8f5]">Add a party</button>
          <button className="mt-2 w-full rounded-xl border border-[#dfe5e0] bg-white px-4 py-3 text-left text-sm font-semibold text-[#35443b] hover:bg-[#f5f8f5]">View reports</button>
        </div>
      </section>
    </div>
  )
}
