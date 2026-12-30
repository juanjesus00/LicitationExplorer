import { Navigate, NavLink, Outlet, createBrowserRouter, Link } from 'react-router-dom'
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
  if (!token) return <Navigate to="/login" replace />
  return (
    <div className="min-h-screen bg-slate-100 text-slate-800">
      <header className="sticky top-0 z-10 border-b border-slate-200 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-6 py-3">
          <Link to="/app/dashboard" className="text-lg font-bold tracking-tight text-emerald-800">LicitaRadar</Link>
          <nav aria-label="Principal" className="flex flex-wrap items-center gap-1 text-sm">
            {APP_LINKS.map((l) => (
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
  return companyId === null ? <CompanySwitcher /> : <Outlet />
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

function Home() {
  return (
    <main className="mx-auto max-w-3xl space-y-10 p-8">
      <section className="space-y-4">
        <h1 className="text-3xl font-semibold">LicitaRadar</h1>
        <p>Encuentre licitaciones públicas que encajan con su empresa.</p>
        <div className="flex gap-4">
          <Link to="/registro" className="rounded bg-emerald-800 px-4 py-2 text-white">Crear cuenta gratis</Link>
          <Link to="/licitaciones" className="underline">Buscar licitaciones</Link>
          <Link to="/login" className="underline">Entrar</Link>
        </div>
      </section>

      <section className="space-y-2">
        <h2 className="text-xl font-semibold">Radar adaptativo</h2>
        <p>El radar puntúa cada licitación según su sector, CPV, territorio y presupuesto. Le explica por qué encaja o no.</p>
      </section>

      <section className="space-y-2">
        <h2 className="text-xl font-semibold">Análisis de pliegos y memoria técnica</h2>
        <p>Extrae requisitos y criterios del pliego, crea una matriz de cumplimiento y un borrador de memoria técnica.</p>
      </section>

      <section className="space-y-2">
        <h2 className="text-xl font-semibold">Planes y precios orientativos</h2>
        <p>Consulte los planes y sus límites antes de registrarse.</p>
        <Link to="/planes" className="underline">Ver planes</Link>
      </section>

      <section className="space-y-4">
        <h2 className="text-xl font-semibold">Preguntas frecuentes</h2>
        <div>
          <h3 className="font-medium">¿Necesito cuenta para buscar?</h3>
          <p>No. La búsqueda pública muestra datos básicos. Las alertas, el análisis y la memoria requieren cuenta.</p>
        </div>
        <div>
          <h3 className="font-medium">¿De dónde salen las licitaciones?</h3>
          <p>Se importan del feed Atom de la Plataforma de Contratación del Sector Público (PLACSP), y también se pueden cargar por archivos CSV o JSON.</p>
        </div>
        <div>
          <h3 className="font-medium">¿Mis documentos son públicos?</h3>
          <p>No. Los documentos de su empresa solo los ven los miembros de la empresa.</p>
        </div>
      </section>

      <section className="space-y-2">
        <h2 className="text-xl font-semibold">Empiece hoy</h2>
        <Link to="/registro" className="inline-block rounded bg-emerald-800 px-4 py-2 text-white">Crear cuenta gratis</Link>
      </section>
    </main>
  )
}

export const router = createBrowserRouter([
  { path: '/', element: <Home /> },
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
