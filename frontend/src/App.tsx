import { useEffect, useState, lazy, Suspense } from 'react'
import { BrowserRouter, Routes, Route, Navigate, useNavigate, useLocation } from 'react-router-dom'
import Sidebar from './components/Sidebar'
import Topbar from './components/Topbar'
import ErrorBoundary from './components/ErrorBoundary'
import { api, clearTokens, hasToken } from './lib/api'
import { Dashboard as DashboardType, Me, PermissionState } from './types'
import './index.css'

const Login = lazy(() => import('./pages/Login'))
const Dashboard = lazy(() => import('./pages/Dashboard'))
const Parties = lazy(() => import('./pages/Parties'))
const Labour = lazy(() => import('./pages/Labour'))
const Production = lazy(() => import('./pages/Production'))
const Bhatta = lazy(() => import('./pages/Bhatta'))
const Inventory = lazy(() => import('./pages/Inventory'))
const SalesPurchases = lazy(() => import('./pages/SalesPurchases'))
const Expenses = lazy(() => import('./pages/Expenses'))
const Payroll = lazy(() => import('./pages/Payroll'))
const Payments = lazy(() => import('./pages/Payments'))
const FinancialYears = lazy(() => import('./pages/FinancialYears'))
const Reports = lazy(() => import('./pages/Reports'))
const Accounting = lazy(() => import('./pages/Accounting'))
const Settings = lazy(() => import('./pages/Settings'))
const Platform = lazy(() => import('./pages/Platform'))

function PageLoader() {
  return (
    <div className="grid min-h-[400px] place-items-center gap-2 text-xs text-[#657168]">
      <div className="h-6 w-6 animate-spin rounded-full border-[3px] border-[#dce4dc] border-t-[#26372b]" />
      <span>Loading…</span>
    </div>
  )
}

function AppShell() {
  const [me, setMe] = useState<Me | null>(null)
  const [dash, setDash] = useState<DashboardType | null>(null)
  const [permissionState, setPermissionState] = useState<PermissionState>({ role: null, permissions: [] })
  const [loading, setLoading] = useState(true)
  const [mobile, setMobile] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()

  async function load() {
    try {
      const [m, d, p] = await Promise.all([api.me(), api.dashboard(), api.permissions()])
      setMe(m)
      setDash(d)
      setPermissionState(p)
    } catch {
      clearTokens()
      setMe(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (hasToken()) load()
    else setLoading(false)
  }, [])

  useEffect(() => {
    if (!mobile) return
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') setMobile(false) }
    const onResize = () => { if (window.innerWidth >= 1024) setMobile(false) }
    window.addEventListener('keydown', onKey)
    window.addEventListener('resize', onResize)
    return () => {
      document.body.style.overflow = prev
      window.removeEventListener('keydown', onKey)
      window.removeEventListener('resize', onResize)
    }
  }, [mobile])

  if (loading) {
    return (
      <div className="grid min-h-[100dvh] place-items-center gap-2 text-xs text-[#657168]">
        <div className="h-6 w-6 animate-spin rounded-full border-[3px] border-[#dce4dc] border-t-[#26372b]" />
        <span>Loading Brick ERP…</span>
      </div>
    )
  }

  if (!me) {
    return (
      <Suspense fallback={<PageLoader />}>
        <Login onSuccess={load} />
      </Suspense>
    )
  }

  function logout() {
    api.logout().catch(() => {}).finally(() => {
      clearTokens()
      setMe(null)
      navigate('/login')
    })
  }

  const active = location.pathname.slice(1) || 'dashboard'

  return (
    <div className="app-shell">
      <div className={`${mobile ? 'animate-fade fixed inset-0 z-20 bg-[#0b110dcc]' : 'hidden'} lg:hidden`} onClick={() => setMobile(false)} />
      <div className={`fixed inset-y-0 left-0 z-30 w-[258px] transition-transform duration-200 ${mobile ? 'translate-x-0' : '-translate-x-full'} lg:translate-x-0`}>
        <Sidebar me={me} permissions={permissionState.permissions} active={active} onNavigate={k => { navigate(`/${k}`); setMobile(false) }} onLogout={logout} />
      </div>
      <main className="min-w-0 flex-1 lg:ml-[258px]">
        <Topbar me={me} active={active} onMenu={() => setMobile(!mobile)} />
        <div className="mx-auto max-w-[1400px] px-3.5 pb-12 pt-5 md:px-[34px] md:pt-[30px]">
          <ErrorBoundary>
            <Suspense fallback={<PageLoader />}>
              <Routes>
                <Route path="/dashboard" element={dash ? <Dashboard data={dash} /> : <PageLoader />} />
                <Route path="/parties" element={<Parties />} />
                <Route path="/labour" element={<Labour />} />
                <Route path="/production" element={<Production />} />
                <Route path="/bhatta" element={<Bhatta />} />
                <Route path="/inventory" element={<Inventory />} />
                <Route path="/sales" element={<SalesPurchases />} />
                <Route path="/expenses" element={<Expenses />} />
                <Route path="/payroll" element={<Payroll />} />
                <Route path="/payments" element={<Payments />} />
                <Route path="/years" element={<FinancialYears />} />
                <Route path="/reports" element={<Reports />} />
                <Route path="/accounting" element={<Accounting />} />
                <Route path="/settings" element={<Settings />} />
                <Route path="/platform" element={me.is_platform_admin ? <Platform /> : <Navigate to="/dashboard" replace />} />
                <Route path="*" element={<Navigate to="/dashboard" replace />} />
              </Routes>
            </Suspense>
          </ErrorBoundary>
        </div>
      </main>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/*" element={<AppShell />} />
      </Routes>
    </BrowserRouter>
  )
}
