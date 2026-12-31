import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { api, errorMessage } from '../../lib/api'
import { useSession } from '../../lib/session'
import { buttonClass, inputClass } from '../auth/AuthPages'
import { Pagination } from './Pagination'
import { DocumentLinks } from './TenderPages'

type PublicTender = {
  id: number
  title: string
  status: string
  status_detail?: string
  procedure?: string
  contract_type_label?: string
  authority: { name: string; website?: string; contact_email?: string; contact_phone?: string; contracting_profile_url?: string } | null
  budget_without_tax: string | null
  submission_deadline: string | null
  days_left: number | null
}

function formatDate(value: string | null | undefined, withTime = false) {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return value
  return withTime ? d.toLocaleString('es-ES', { dateStyle: 'medium', timeStyle: 'short' }) : d.toLocaleDateString('es-ES', { dateStyle: 'medium' })
}

type Territory = { id: number; name: string; slug: string }

const STATUS_LABEL: Record<string, string> = { open: 'Abierta', closing: 'Cierra pronto', closed: 'Cerrada' }

function PublicShell({ children }: { children: React.ReactNode }) {
  const loggedIn = useSession((s) => s.accessToken !== null)
  return (
    <main className="mx-auto max-w-4xl space-y-6 p-6">
      <header className="flex items-center justify-between">
        <Link to="/" className="font-semibold text-emerald-900">LicitaRadar</Link>
        {loggedIn
          ? <Link to="/app/dashboard" className="text-sm underline">Ir a mi panel</Link>
          : <Link to="/login" className="text-sm underline">Entrar</Link>}
      </header>
      {children}
    </main>
  )
}

function TenderList({ params, title }: { params: string; title: string }) {
  const [page, setPage] = useState(1)
  useEffect(() => { setPage(1) }, [params])
  const query = new URLSearchParams(params)
  if (page > 1) query.set('page', String(page))
  const { data, isLoading, error } = useQuery({
    queryKey: ['public-tenders', query.toString()],
    queryFn: async () => (await api.get<{ results: PublicTender[]; count: number } | PublicTender[]>(`/tenders/?${query}`)).data,
  })
  const rows = Array.isArray(data) ? data : data?.results ?? []
  const count = Array.isArray(data) ? data.length : data?.count ?? 0
  return (
    <PublicShell>
      <h1 className="text-2xl font-semibold">{title}</h1>
      {isLoading && <p>Cargando…</p>}
      {error && <p role="alert" className="text-red-700">{errorMessage(error)}</p>}
      <ul className="divide-y rounded bg-white shadow">
        {rows.map((t) => (
          <li key={t.id} className="p-4">
            <Link to={`/licitaciones/${t.id}`} className="font-medium text-emerald-900 underline">{t.title}</Link>
            <p className="text-sm text-slate-600">
              {t.authority?.name} · {t.status_detail || STATUS_LABEL[t.status] || t.status}
              {t.procedure && ` · ${t.procedure}`}
              {t.contract_type_label && ` · ${t.contract_type_label}`}
              {t.days_left !== null && ` · quedan ${t.days_left} días`}
            </p>
          </li>
        ))}
      </ul>
      {!isLoading && rows.length === 0 && <p>No hay licitaciones en esta página.</p>}
      <Pagination page={page} count={count} onChange={setPage} />
    </PublicShell>
  )
}

// Filtros públicos: texto, estado, tipo, plazo y presupuesto. Se pasan a la API como query string.
export function PublicTendersPage() {
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [contractType, setContractType] = useState('')
  const [deadline, setDeadline] = useState('')
  const [budgetMin, setBudgetMin] = useState('')
  const [budgetMax, setBudgetMax] = useState('')
  const [applied, setApplied] = useState('')

  const apply = (e: React.FormEvent) => {
    e.preventDefault()
    const p = new URLSearchParams()
    if (q) p.set('q', q)
    if (status) p.set('status', status)
    if (contractType) p.set('contract_type', contractType)
    if (deadline) p.set('deadline', deadline)
    if (budgetMin) p.set('budget_min', budgetMin)
    if (budgetMax) p.set('budget_max', budgetMax)
    setApplied(p.toString())
  }

  return (
    <PublicShell>
      <h1 className="text-2xl font-semibold">Licitaciones públicas</h1>
      <form onSubmit={apply} className="grid gap-3 rounded bg-white p-4 shadow sm:grid-cols-3">
        <label className="text-sm sm:col-span-3">Palabras
          <input className={inputClass + ' mt-1'} value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ej.: limpieza" />
        </label>
        <label className="text-sm">Estado
          <select className={inputClass + ' mt-1'} value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">Todos</option>
            <option value="open">Abierta</option>
            <option value="closing">Cierra pronto</option>
            <option value="closed">Cerrada</option>
          </select>
        </label>
        <label className="text-sm">Tipo de contrato
          <select className={inputClass + ' mt-1'} value={contractType} onChange={(e) => setContractType(e.target.value)}>
            <option value="">Todos</option>
            <option value="services">Servicios</option>
            <option value="supplies">Suministros</option>
            <option value="works">Obras</option>
          </select>
        </label>
        <label className="text-sm">Plazo
          <select className={inputClass + ' mt-1'} value={deadline} onChange={(e) => setDeadline(e.target.value)}>
            <option value="">Cualquiera</option>
            <option value="hoy">Hoy</option>
            <option value="3">3 días</option>
            <option value="7">7 días</option>
            <option value="15">15 días</option>
            <option value="30">30 días</option>
          </select>
        </label>
        <label className="text-sm">Presupuesto mínimo (€)
          <input type="number" min="0" className={inputClass + ' mt-1'} value={budgetMin} onChange={(e) => setBudgetMin(e.target.value)} />
        </label>
        <label className="text-sm">Presupuesto máximo (€)
          <input type="number" min="0" className={inputClass + ' mt-1'} value={budgetMax} onChange={(e) => setBudgetMax(e.target.value)} />
        </label>
        <button type="submit" className={buttonClass + ' sm:col-span-3'}>Aplicar filtros</button>
      </form>
      <TenderList params={applied} title="Resultados" />
    </PublicShell>
  )
}

export function PublicTenderDetailPage() {
  const { id } = useParams()
  const { data: t, error } = useQuery({
    queryKey: ['public-tender', id],
    queryFn: async () => (await api.get(`/tenders/${id}/`)).data,
  })
  if (error) return <PublicShell><p role="alert" className="text-red-700">{errorMessage(error)}</p></PublicShell>
  if (!t) return <PublicShell><p>Cargando…</p></PublicShell>
  return (
    <PublicShell>
      <h1 className="text-2xl font-semibold">{t.title}</h1>
      <p className="text-slate-600">{t.authority?.name} · Expediente {t.file_number}</p>
      {t.official_url && (
        <a className="inline-block rounded bg-emerald-800 px-4 py-2 font-medium text-white hover:bg-emerald-900"
          href={t.official_url} target="_blank" rel="noreferrer">
          Ver en la Plataforma de Contratación
        </a>
      )}
      <section>
        <h2 className="mb-2 text-lg font-semibold">Estado del procedimiento</h2>
        <dl className="grid gap-3 rounded bg-white p-4 shadow sm:grid-cols-2">
          <dt>Estado</dt><dd>{t.process?.estado ?? t.status_detail ?? STATUS_LABEL[t.status] ?? t.status}</dd>
          <dt>Procedimiento</dt><dd>{t.process?.procedimiento ?? t.procedure ?? '—'}</dd>
          <dt>Tipo</dt><dd>{t.process?.tipo ?? t.contract_type_label ?? t.contract_type ?? '—'}</dd>
          <dt>Fecha de anuncio</dt><dd>{formatDate(t.process?.fechas?.anuncio ?? t.notice_date)}</dd>
          <dt>Ofertas</dt><dd>{formatDate(t.process?.fechas?.ofertas ?? t.submission_deadline, true)}</dd>
          <dt>Adjudicación</dt><dd>{formatDate(t.process?.fechas?.adjudicacion ?? t.award?.award_date)}</dd>
          <dt>Contrato final</dt><dd>{formatDate(t.process?.fechas?.contrato_final ?? t.award?.formalization_date)}</dd>
        </dl>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold">Datos económicos y plazo</h2>
        <dl className="grid gap-3 rounded bg-white p-4 shadow sm:grid-cols-2">
          <dt>Presupuesto sin impuestos</dt><dd>{t.budget_without_tax ? `${Number(t.budget_without_tax).toLocaleString('es-ES')} €` : '—'}</dd>
          <dt>Presupuesto con impuestos</dt><dd>{t.budget_with_tax ? `${Number(t.budget_with_tax).toLocaleString('es-ES')} €` : '—'}</dd>
          <dt>Valor estimado</dt><dd>{t.estimated_value ? `${Number(t.estimated_value).toLocaleString('es-ES')} €` : '—'}</dd>
          <dt>Duración</dt><dd>{t.duration_months ? `${t.duration_months} meses` : '—'}</dd>
          <dt>Lugar de ejecución</dt><dd>{t.execution_place || t.municipality_name || t.province_name || '—'}</dd>
        </dl>
      </section>
      {t.award && (
        <section>
          <h2 className="mb-2 text-lg font-semibold">Adjudicación</h2>
          <dl className="grid gap-3 rounded bg-white p-4 shadow sm:grid-cols-2">
            <dt>Adjudicatario</dt><dd>{t.award.winner || '—'}</dd>
            <dt>Importe</dt><dd>{t.award.amount ? `${Number(t.award.amount).toLocaleString('es-ES')} €` : '—'}</dd>
            <dt>Fecha de adjudicación</dt><dd>{formatDate(t.award.award_date)}</dd>
            <dt>Contrato final</dt><dd>{formatDate(t.award.formalization_date)}</dd>
          </dl>
        </section>
      )}
      {t.description && <p>{t.description}</p>}
      <section>
        <h2 className="mb-2 text-lg font-semibold">Documentos del pliego</h2>
        <DocumentLinks id={id!} />
      </section>
      {t.authority && (
        <section className="rounded bg-white p-4 shadow">
          <h2 className="mb-2 font-semibold">Contacto del órgano</h2>
          <ul className="space-y-1 text-sm">
            {t.authority.contact_email && <li>Email: <a className="underline" href={`mailto:${t.authority.contact_email}`}>{t.authority.contact_email}</a></li>}
            {t.authority.contact_phone && <li>Teléfono: {t.authority.contact_phone}</li>}
            {t.authority.website && <li>Web: <a className="underline" href={t.authority.website}>{t.authority.website}</a></li>}
            {t.authority.contracting_profile_url && <li>Perfil de contratante: <a className="underline" href={t.authority.contracting_profile_url}>Abrir</a></li>}
            {!t.authority.contact_email && !t.authority.contact_phone && <li>Sin contacto registrado.</li>}
          </ul>
        </section>
      )}
      <p className="rounded bg-emerald-50 p-4">
        Para guardar esta licitación, ver el análisis y recibir alertas, <Link to="/registro" className="underline">cree una cuenta</Link>.
      </p>
    </PublicShell>
  )
}

// Páginas SEO por territorio o sector. Busca el territorio por slug y filtra por su id.
function TerritoryPage({ kind, path, title }: { kind: 'community' | 'province' | 'municipality'; path: string; title: string }) {
  const { slug } = useParams()
  const { data: territory, error } = useQuery({
    queryKey: ['territory', path, slug],
    queryFn: async () => {
      const rows = (await api.get<Territory[] | { results: Territory[] }>(`/territories/${path}/`)).data
      const list = Array.isArray(rows) ? rows : rows.results
      return list.find((r) => r.slug === slug) ?? null
    },
  })
  if (error) return <PublicShell><p role="alert" className="text-red-700">{errorMessage(error)}</p></PublicShell>
  if (territory === undefined) return <PublicShell><p>Cargando…</p></PublicShell>
  if (territory === null) return <PublicShell><p>No encontramos esta página.</p></PublicShell>
  return <TenderList params={`${kind}=${territory.id}`} title={`${title}: ${territory.name}`} />
}

export function PublicCommunityPage() {
  return <TerritoryPage kind="community" path="autonomous-communities" title="Licitaciones en" />
}

export function PublicProvincePage() {
  return <TerritoryPage kind="province" path="provinces" title="Licitaciones en la provincia de" />
}

export function PublicMunicipalityPage() {
  return <TerritoryPage kind="municipality" path="municipalities" title="Licitaciones en el ayuntamiento de" />
}

export function PublicSectorPage() {
  const { slug } = useParams()
  return <TenderList params={`q=${encodeURIComponent(slug ?? '')}`} title={`Licitaciones del sector: ${slug}`} />
}
