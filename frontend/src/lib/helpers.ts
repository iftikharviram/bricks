export function money(v: string | number): string {
  return new Intl.NumberFormat('en-PK', { minimumFractionDigits: 0, maximumFractionDigits: 2 }).format(Number(v || 0))
}

export function qty(v: string | number): string {
  return new Intl.NumberFormat('en-PK', { minimumFractionDigits: 0, maximumFractionDigits: 2 }).format(Number(v || 0))
}

export function today(): string {
  return new Date().toISOString().slice(0, 10)
}

export function roleLabel(v: string): string {
  const roles: Record<string, string> = {
    customer: 'Customer',
    supplier: 'Supplier',
    labour: 'Labour',
    jamadaar: 'Jamadaar',
    general: 'General',
  }
  return roles[v] || v
}

export function useDebounce<T>(value: T, delay: number): T {
  // This is a simple hook-like function, but since we can't use hooks outside components,
  // we'll provide a utility for components to use with useState
  return value
}
