import {Me} from '../types'

const titles: Record<string,string> = {
  dashboard: 'Dashboard', parties: 'Parties & Khata', labour: 'Labour', production: 'Production',
  bhatta: 'Bhatta', inventory: 'Inventory', sales: 'Sales & Purchases', expenses: 'Expenses',
  payroll: 'Payroll', payments: 'Payments', years: 'Financial Years', accounting: 'Accounting',
  reports: 'Reports', settings: 'Company & Users', platform: 'Platform Admin',
}

export default function Topbar({me,active,onMenu}:{me:Me;active:string;onMenu:()=>void}){
  return <header className="sticky top-0 z-20 flex min-h-[72px] items-center justify-between gap-3 border-b border-[#e5e9e5] bg-white px-3.5 md:min-h-[86px] md:px-[34px]">
    <div className="flex min-w-0 items-center gap-3">
      <button aria-label="Open menu" className="grid h-11 w-11 shrink-0 place-items-center rounded-lg border border-[#e1e6e2] bg-white text-lg text-[#536159] lg:hidden" onClick={onMenu}>☰</button>
      <div className="min-w-0 md:hidden">
        <div className="truncate text-base font-semibold tracking-tight text-[#18251c]">{titles[active] || 'Dashboard'}</div>
      </div>
      <div className="hidden min-w-0 md:block"><div className="mb-1 text-[11px] text-[#89938d]">Brick ERP / <b className="font-semibold text-[#5c6961]">{titles[active] || 'Dashboard'}</b></div><h1 className="m-0 truncate text-lg font-semibold tracking-tight">Good morning, {me.full_name.split(' ')[0]}</h1></div>
    </div>
    <div className="flex items-center gap-2">
      <button aria-label="Search" className="hidden h-10 w-10 rounded-lg border border-[#e1e6e2] bg-white text-[#536159] md:block">⌕</button>
      <button aria-label="Notifications" className="hidden h-10 w-10 rounded-lg border border-[#e1e6e2] bg-white text-[#536159] md:block">♧</button>
      <div className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-[#19231d] text-xs font-extrabold text-[#dff79a]">{me.full_name.slice(0,1).toUpperCase()}</div>
    </div>
  </header>
}
