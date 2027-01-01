import { Navigate, NavLink, Outlet, createBrowserRouter, Link, useLocation } from 'react-router-dom'
import { LandingPage } from '../features/landing/LandingPage'
import { useSession } from '../lib/session'
import { LoginPage, RegisterPage, ResetPasswordPage } from '../features/auth/AuthPages'
import { TenderDetailPage, TendersListPage } from '../features/tenders/TenderPages'
import { CompanyProfilePage, OnboardingPage } from '../features/company/CompanyPages'
import { AlertsPage, DashboardPage, RecommendationsPage } from '../features/radar/RadarPages'
import { IngestionPage } from '../features/admin/AdminPages'
import { AnalysesPage, AnalysisDetailPage } from '../features/analysis/AnalysisPages'
import { MemoryPage } from '../features/technical-memory/MemoryPages'
import { PipelinePage, PlansPage, SubscriptionPage } from '../features/billing/BillingPages'
import { CompanySwitcher } from '../features/company/CompanySwitcher'
import { CompanyDocumentsPage, CompanyMembersPage } from '../features/company/CompanyAdminPages'
import { AdminHomePage, CalendarPage, MemoriesPage, SavedTendersPage, SettingsPage } from '../features/workspace/WorkspacePages'
import { NotificationsPage } from '../features/workspace/NotificationsPage'
import {
  PublicCommunityPage, PublicMunicipalityPage, PublicProvincePage, PublicSectorPage,
  PublicTenderDetailPage, PublicTendersPage,
} from '../features/tenders/PublicTenderPages'

// Rutas privadas: exigen sesión. Las páginas se añaden por fase.
function RequireAuth() {
  const token = useSession((s) => s.accessToken)
  const accountType = useSession((s) => s.accountType)
  // La persona física solo ve licitaciones en el menú.
  const links = accountType === 'individual' ? APP_LINKS.filter((l) => l.to === '/app/licitaciones') : APP_LINKS
  if (!token) return <Navigate to="/login" replace />
  return (
    <div className="min-h-screen bg-slate-100 text-slate-800">
      <header className="sticky top-0 z-10 border-b border-slate-200 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-6 py-3">
          <Link to={accountType === 'individual' ? '/app/licitaciones' : '/app/dashboard'} className="text-lg font-bold tracking-tight text-emerald-800">LicitaRadar</Link>
          <nav aria-label="Principal" className="flex flex-wrap items-center gap-1 text-sm">
            {links.map((l) => (
              <NavLink key={l.to} to={l.to} className={({ isActive }) =>
                `rounded-md px-3 py-1.5 transition ${isActive ? 'bg-emerald-100 font-semibold text-emerald-900' : 'text-slate-600 hover:bg-slate-100'}`}>
                {l.label}
              </NavLink>
            ))}
          </nav>
          <div className="flex items-center gap-3">
            <CompanySwitcher />
            <button onClick={() => useSession.getState().logout()} className="rounded-md px-3 py-1.5 text-sm text-slate-600 hover:bg-slate-100">Salir</button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-7xl p-6"><CompanyGate /></main>
    </div>
  )
}

// Enlaces del menú privado. Todas las rutas existen en la tabla de abajo.
const APP_LINKS = [
  { to: '/app/dashboard', label: 'Panel' },
  { to: '/app/licitaciones', label: 'Licitaciones' },
  { to: '/app/recomendadas', label: 'Recomendadas' },
  { to: '/app/guardadas', label: 'Guardadas' },
  { to: '/app/analisis', label: 'Análisis' },
  { to: '/app/memorias', label: 'Memorias' },
  { to: '/app/empresa', label: 'Mi empresa' },
  { to: '/app/empresa/documentos', label: 'Documentos' },
  { to: '/app/empresa/usuarios', label: 'Equipo' },
  { to: '/app/alertas', label: 'Alertas' },
  { to: '/app/configuracion', label: 'Configuración' },
]

// Muestra las páginas solo cuando hay una empresa activa. Si no, muestra el selector o el alta.
function CompanyGate() {
  const companyId = useSession((s) => s.companyId)
  return companyId === null ? <CompanySwitcher /> : <AccountScope />
}

// La cuenta de persona física solo puede ver licitaciones dentro de la app.
function AccountScope() {
  const accountType = useSession((s) => s.accountType)
  const location = useLocation()
  const isTenderPath = location.pathname === '/app/licitaciones' || location.pathname.startsWith('/app/licitaciones/')
  if (accountType === 'individual' && !isTenderPath) return <Navigate to="/app/licitaciones" replace />
  return <Outlet />
}

function HowItWorksPage() {
  return (
    <main className="mx-auto max-w-2xl space-y-4 p-8">
      <h1 className="text-3xl font-semibold">Cómo funciona</h1>
      <ol className="list-decimal space-y-2 pl-5">
        <li>Cree su cuenta y su empresa.</li>
        <li>Complete el perfil: sector, CPV, territorio y presupuesto.</li>
        <li>Revise las licitaciones recomendadas y guarde las que le interesan.</li>
        <li>Analice el pliego y prepare la memoria técnica.</li>
        <li>Siga cada oportunidad en el pipeline.</li>
      </ol>
      <Link to="/registro" className="inline-block underline">Crear cuenta</Link>
    </main>
  )
}

export const router = createBrowserRouter([
  { path: '/', element: <LandingPage /> },
  { path: '/login', element: <LoginPage /> },
  { path: '/registro', element: <RegisterPage /> },
  { path: '/planes', element: <PlansPage /> },
  { path: '/como-funciona', element: <HowItWorksPage /> },
  { path: '/recuperar-contrasena', element: <ResetPasswordPage /> },
  { path: '/licitaciones', element: <PublicTendersPage /> },
  { path: '/licitaciones/:id', element: <PublicTenderDetailPage /> },
  { path: '/licitaciones/comunidad/:slug', element: <PublicCommunityPage /> },
  { path: '/licitaciones/provincia/:slug', element: <PublicProvincePage /> },
  { path: '/licitaciones/ayuntamiento/:slug', element: <PublicMunicipalityPage /> },
  { path: '/licitaciones/sector/:slug', element: <PublicSectorPage /> },
  {
    path: '/app',
    element: <RequireAuth />,
    children: [
      { path: 'dashboard', element: <DashboardPage /> },
      { path: 'recomendadas', element: <RecommendationsPage /> },
      { path: 'alertas', element: <AlertsPage /> },
      { path: 'notificaciones', element: <NotificationsPage /> },
      { path: 'admin/importar', element: <IngestionPage /> },
      { path: 'pipeline', element: <PipelinePage /> },
      { path: 'suscripcion', element: <SubscriptionPage /> },
      { path: 'analisis', element: <AnalysesPage /> },
      { path: 'analisis/:id', element: <AnalysisDetailPage /> },
      { path: 'analisis/:analysisId/memoria', element: <MemoryPage /> },
      { path: 'onboarding', element: <OnboardingPage /> },
      { path: 'empresa', element: <CompanyProfilePage /> },
      { path: 'empresa/documentos', element: <CompanyDocumentsPage /> },
      { path: 'empresa/usuarios', element: <CompanyMembersPage /> },
      { path: 'licitaciones', element: <TendersListPage /> },
      { path: 'licitaciones/:id', element: <TenderDetailPage /> },
      { path: 'guardadas', element: <SavedTendersPage /> },
      { path: 'calendario', element: <CalendarPage /> },
      { path: 'memorias', element: <MemoriesPage /> },
      { path: 'memorias/:analysisId', element: <MemoryPage /> },
      { path: 'configuracion', element: <SettingsPage /> },
      { path: 'admin', element: <AdminHomePage /> },
    ],
  },
  { path: '*', element: <Navigate to="/" replace /> },
])
