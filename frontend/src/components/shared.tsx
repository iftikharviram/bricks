import { useState, useEffect, useCallback, useRef } from 'react'
import { money } from '../lib/helpers'

export function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return <label className="block text-sm font-medium text-[#3d4b40]">{label}{children}</label>
}

export function Modal({ title, close, children, wide }: { title: string; close: () => void; children: React.ReactNode; wide?: boolean }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') close() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [close])
  return (
    <div className="animate-fade fixed inset-0 z-50 flex items-end justify-center bg-black/40 sm:items-center sm:p-4">
      <div className={`sheet-in max-h-[88dvh] w-full overflow-y-auto overscroll-contain rounded-t-2xl bg-white p-5 pb-8 shadow-xl sm:max-h-[92vh] sm:rounded-2xl sm:pb-5 ${wide ? 'sm:max-w-3xl' : 'sm:max-w-lg'}`}>
        <div className="mx-auto mb-3 h-1 w-10 rounded-full bg-[#e3e8e4] sm:hidden" />
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-[#18251c]">{title}</h2>
          <button onClick={close} aria-label="Close" className="-mr-1 grid h-10 w-10 shrink-0 place-items-center rounded-lg text-xl text-[#7a857c] hover:bg-[#f5f7f5]">×</button>
        </div>
        <div className="mt-5">{children}</div>
      </div>
    </div>
  )
}

export function Actions({ saving, label, onCancel }: { saving: boolean; label: string; onCancel?: () => void }) {
  return (
    <div className={`gap-2 pt-2 sm:flex sm:justify-end ${onCancel ? 'grid grid-cols-2' : 'grid grid-cols-1'}`}>
      {onCancel && <button type="button" onClick={onCancel} className="w-full rounded-xl border border-[#d9e0da] px-4 py-3 text-sm font-semibold sm:w-auto">Cancel</button>}
      <button type="submit" disabled={saving} className="w-full rounded-xl bg-[#26372b] px-4 py-3 text-sm font-semibold text-white disabled:opacity-60 sm:w-auto">{saving ? 'Saving…' : label}</button>
    </div>
  )
}

export function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-2xl border border-[#e1e7e2] bg-white p-4 shadow-sm">
      <div className="text-xs font-semibold uppercase tracking-wide text-[#7a857c]">{label}</div>
      <div className="mt-1 text-2xl font-bold text-[#18251c]">{value}</div>
    </div>
  )
}

export function Mini({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-xl bg-[#f7f9f7] p-3">
      <div className="text-[11px] uppercase tracking-wide text-[#7a857c]">{label}</div>
      <div className="mt-1 font-bold text-[#26372b]">{value}</div>
    </div>
  )
}

export function Input({ label, value, onChange, type = 'text', required = true, placeholder }: {
  label: string; value: string; onChange: (v: string) => void; type?: string; required?: boolean; placeholder?: string
}) {
  return (
    <label className="block text-sm font-medium text-[#3d4b40]">
      {label}
      <input className="input" type={type} value={value} onChange={e => onChange(e.target.value)} required={required} placeholder={placeholder} />
    </label>
  )
}

export function Select({ label, value, onChange, options }: {
  label: string; value: string; onChange: (v: string) => void; options: { value: string; label: string }[]
}) {
  return (
    <label className="block text-sm font-medium text-[#3d4b40]">
      {label}
      <select className="input" value={value} onChange={e => onChange(e.target.value)} required>
        <option value="">Select…</option>
        {options.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
    </label>
  )
}

export function Empty({ text, colSpan = 8 }: { text: string; colSpan?: number }) {
  return <tr><td colSpan={colSpan} className="p-10 text-center text-sm text-[#657168]">{text}</td></tr>
}

export function Metric({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="card p-5">
      <span className="text-[10px] text-[#77837c]">{label}</span>
      <strong className="mt-2 block text-xl">PKR {money(value)}</strong>
    </div>
  )
}

export function Header({ eyebrow, title, text }: { eyebrow: string; title: string; text: string }) {
  return (
    <div>
      <span className="eyebrow">{eyebrow}</span>
      <h2 className="mt-1 text-2xl font-semibold">{title}</h2>
      <p className="mt-1 text-xs text-[#6b776f]">{text}</p>
    </div>
  )
}

export function useDebouncedValue(value: string, delay = 250): string {
  const [debounced, setDebounced] = useState(value)
  useEffect(() => {
    const t = setTimeout(() => setDebounced(value), delay)
    return () => clearTimeout(t)
  }, [value, delay])
  return debounced
}

export function Pagination({ page, total, perPage, onChange }: { page: number; total: number; perPage: number; onChange: (p: number) => void }) {
  const totalPages = Math.ceil(total / perPage)
  if (totalPages <= 1) return null
  const pages: (number | '...')[] = []
  for (let i = 1; i <= totalPages; i++) {
    if (i === 1 || i === totalPages || (i >= page - 2 && i <= page + 2)) pages.push(i)
    else if (pages[pages.length - 1] !== '...') pages.push('...')
  }
  return (
    <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#edf0ed] px-4 py-3">
      <span className="text-xs text-[#657168]">Showing {(page - 1) * perPage + 1}–{Math.min(page * perPage, total)} of {total}</span>
      <div className="flex items-center gap-1">
        <button disabled={page <= 1} onClick={() => onChange(page - 1)} className="rounded-lg border border-[#d9e0da] px-3.5 py-2 text-xs font-semibold disabled:opacity-40 sm:py-1.5">Prev</button>
        <span className="px-3 text-xs font-semibold text-[#35443b] sm:hidden">{page} / {totalPages}</span>
        <div className="hidden gap-1 sm:flex">
          {pages.map((p, i) => p === '...' ? <span key={`e${i}`} className="px-2 py-1.5 text-xs">…</span> : (
            <button key={p} onClick={() => onChange(p)} className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${p === page ? 'bg-[#26372b] text-white' : 'border border-[#d9e0da] hover:bg-[#f5f7f5]'}`}>{p}</button>
          ))}
        </div>
        <button disabled={page >= totalPages} onClick={() => onChange(page + 1)} className="rounded-lg border border-[#d9e0da] px-3.5 py-2 text-xs font-semibold disabled:opacity-40 sm:py-1.5">Next</button>
      </div>
    </div>
  )
}

export function useDebounce(callback: (...args: any[]) => void, delay: number) {
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const callbackRef = useRef(callback)
  callbackRef.current = callback

  return useCallback((...args: any[]) => {
    if (timeoutRef.current) clearTimeout(timeoutRef.current)
    timeoutRef.current = setTimeout(() => callbackRef.current(...args), delay)
  }, [delay])
}

export type Column<T> = {
  key: string
  header: string
  render: (row: T) => React.ReactNode
  align?: 'left' | 'right'
  /** Card title on mobile — mark exactly one column. */
  primary?: boolean
  /** Action buttons column — render must return a fragment of buttons (no wrapper div). */
  actions?: boolean
  /** Skip on mobile cards (use for values already shown in the primary title). */
  hideOnMobile?: boolean
}

/**
 * Responsive table: full table on md+ screens, stacked summary cards on phones.
 * Cards show the primary column as title, remaining columns as label/value pairs,
 * and the actions column as full-width buttons.
 */
export function DataTable<T>({ columns, rows, rowKey, empty = 'No records found.', minWidth, dense, sticky }: {
  columns: Column<T>[]
  rows: T[]
  rowKey: (row: T) => string | number
  empty?: string
  minWidth?: number
  /** Smaller text + plain header, for compact report-style tables. */
  dense?: boolean
  /** Keep sticky header working when a parent element scrolls (use inside scrollable modals). */
  sticky?: boolean
}) {
  if (rows.length === 0) {
    return <div className="p-10 text-center text-sm text-[#657168]">{empty}</div>
  }
  const primaryCol = columns.find(c => c.primary) || columns.find(c => !c.actions)
  const infoCols = columns.filter(c => c !== primaryCol && !c.actions && !c.hideOnMobile)
  const actionCol = columns.find(c => c.actions)
  const cellPad = dense ? 'p-2' : 'px-4 py-3'
  const cellText = dense ? 'text-xs' : 'text-sm'
  const alignCls = (c: Column<T>) => (c.align === 'right' ? 'text-right' : '')
  const theadCls = dense
    ? 'border-b border-[#edf0ed] text-[#7a867f]'
    : 'bg-[#f7f9f7] text-xs uppercase tracking-wide text-[#7a857c]'
  const action = (c: Column<T>, row: T, mobile?: boolean) =>
    mobile
      ? <div key={c.key} className="mt-3 flex flex-wrap gap-2 [&>button]:grow">{c.render(row)}</div>
      : (
        <td key={c.key} className={`${cellPad} ${alignCls(c)}`}>
          <div className="flex flex-wrap justify-end gap-2">{c.render(row)}</div>
        </td>
      )

  return (
    <>
      <div className={sticky ? 'hidden md:block' : 'hidden overflow-x-auto md:block'}>
        <table className={`w-full text-left ${cellText}`} style={minWidth ? { minWidth } : undefined}>
          <thead className={`${theadCls} ${sticky ? 'sticky top-0 z-10 bg-[#f7f9f7]' : ''}`}>
            <tr>{columns.map(c => <th key={c.key} className={`${cellPad} ${alignCls(c)}`}>{c.header}</th>)}</tr>
          </thead>
          <tbody className="divide-y divide-[#edf0ed]">
            {rows.map(r => (
              <tr key={rowKey(r)} className="hover:bg-[#fbfcfb]">
                {columns.map(c => c.actions ? action(c, r) : (
                  <td key={c.key} className={`${cellPad} ${alignCls(c)}`}>{c.render(r)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="divide-y divide-[#edf0ed] md:hidden">
        {rows.map(r => (
          <div key={rowKey(r)} className="p-4">
            <div className="text-sm font-semibold text-[#26372b]">{primaryCol!.render(r)}</div>
            {infoCols.length > 0 && (
              <div className="mt-2 grid grid-cols-2 gap-x-3 gap-y-2">
                {infoCols.map(c => (
                  <div key={c.key} className="min-w-0">
                    <div className="text-[10px] uppercase tracking-wide text-[#89938b]">{c.header}</div>
                    <div className="mt-0.5 text-[13px] text-[#3f4d44]">{c.render(r)}</div>
                  </div>
                ))}
              </div>
            )}
            {actionCol && action(actionCol, r, true)}
          </div>
        ))}
      </div>
    </>
  )
}
