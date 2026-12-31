import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { useState } from 'react'
import { api, errorMessage } from '../../lib/api'
import { useSession } from '../../lib/session'
import { buttonClass, inputClass } from '../auth/AuthPages'
import { Pagination } from './Pagination'

type TenderDoc = { id: number; doc_type: string; title: string; official_url: string }

const DOC_TYPE_LABEL: Record<string, string> = {
  ppt: 'PPT (pliego técnico)', pcap: 'PCAP (pliego administrativo)', notice: 'Anuncio',
  annex: 'Anexo', clarification: 'Aclaración', minutes: 'Acta', award: 'Adjudicación', other: 'Otro',
}

function formatDate(value: string | null | undefined, withTime = false) {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return value
  return withTime ? d.toLocaleString('es-ES', { dateStyle: 'medium', timeStyle: 'short' }) : d.toLocaleDateString('es-ES', { dateStyle: 'medium' })
}

// Acceso directo a los documentos del pliego (PPT, PCAP, etc.) que tengan enlace oficial.
export function DocumentLinks({ id }: { id: string }) {
  const { data: docs = [], isLoading } = useQuery({
    queryKey: ['tender-documents', id],
    queryFn: async () => (await api.get<TenderDoc[]>(`/tenders/${id}/documents/`)).data,
  })
  if (isLoading) return <p>Cargando documentos…</p>
  const available = docs.filter((d) => d.official_url)
  if (available.length === 0) return <p className="text-sm">No hay documentos disponibles para esta licitación.</p>
  return (
    <ul className="divide-y rounded bg-white text-sm shadow">
      {available.map((d) => (
        <li key={d.id} className="flex flex-wrap items-center justify-between gap-2 p-3">
          <span><strong className="font-medium">{DOC_TYPE_LABEL[d.doc_type] ?? d.doc_type}:</strong> {d.title || d.doc_type}</span>
          <a className="whitespace-nowrap rounded bg-emerald-800 px-3 py-1 text-white hover:bg-emerald-900"
            href={d.official_url} target="_blank" rel="noreferrer" download>
            {d.doc_type === 'ppt' ? 'Descargar PPT' : 'Descargar'}
          </a>
        </li>
      ))}
    </ul>
  )
}

type TenderRow = {
  id: number
  title: string
  status: string
  status_detail?: string
  procedure?: string
  contract_type_label?: string
  community_name?: string
  province_name?: string
  authority: { name: string } | null
  budget_without_tax: string | null
  submission_deadline: string | null
  days_left: number | null
  company_state: { saved: boolean; discarded: boolean; pipeline: string } | null
}

const STATUS_LABEL: Record<string, string> = { open: 'Abierta', closing: 'Cierra pronto', closed: 'Cerrada' }

export type TerritoryValues = { community: string; province: string; island: string; municipality: string }

export type TerritoryKey = keyof TerritoryValues

// Filtro de territorio:
// - Canarias: comunidad -> isla -> municipio.
// - Resto: comunidad -> provincia -> municipio.
// Al cambiar la comunidad se limpian provincia, isla y municipio; al cambiar la provincia o la isla se limpia el municipio.
export function TerritorySelects({ community, province, island, municipality, onChange }: TerritoryValues & {
  onChange: (key: TerritoryKey, value: string) => void
}) {
  const { data: communities = [] } = useQuery({
    queryKey: ['territory-communities'],
    queryFn: async () => (await api.get<{ id: number; name: string }[]>('/territories/autonomous-communities/')).data,
  })
  const selectedCommunity = communities.find((c) => String(c.id) === community)
  const isCanarias = selectedCommunity?.name === 'Canarias'
  const { data: provinces = [] } = useQuery({
    queryKey: ['territory-provinces', community],
    enabled: !!community && !isCanarias,
    queryFn: async () => (await api.get<{ id: number; name: string }[]>(
      `/territories/provinces/?community=${community}`)).data,
  })
  const { data: islands = [] } = useQuery({
    queryKey: ['territory-islands', community],
    enabled: !!community && isCanarias,
    queryFn: async () => (await api.get<{ id: number; name: string; province: number }[]>(
      `/territories/islands/?community=${community}`)).data,
  })
  const muniQuery = new URLSearchParams()
  if (isCanarias) {
    if (island) muniQuery.set('island', island)
    else if (community) muniQuery.set('community', community)
  } else if (province) {
    muniQuery.set('province', province)
  }
  const muniEnabled = isCanarias ? !!community : !!province
  const { data: municipalities = [] } = useQuery({
    queryKey: ['territory-municipalities', muniQuery.toString()],
    enabled: muniEnabled,
    queryFn: async () => (await api.get<{ id: number; name: string }[]>(
      `/territories/municipalities/?${muniQuery}`)).data,
  })
  return (
    <div className="contents">
      <select aria-label="Comunidad autónoma" className={inputClass} value={community}
        onChange={(e) => onChange('community', e.target.value)}>
        <option value="">Todas las comunidades</option>
        {communities.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
      </select>
      {isCanarias && (
        <select aria-label="Isla" className={inputClass} value={island}
          onChange={(e) => onChange('island', e.target.value)}>
          <option value="">Todas las islas</option>
          {islands.map((i) => <option key={i.id} value={i.id}>{i.name}</option>)}
        </select>
      )}
      {!isCanarias && (
        <select aria-label="Provincia" className={inputClass} value={province}
          disabled={!community}
          onChange={(e) => onChange('province', e.target.value)}>
          <option value="">{community ? 'Todas las provincias' : 'Elija primero la comunidad'}</option>
          {provinces.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
      )}
      <select aria-label="Municipio" className={inputClass} value={municipality}
        disabled={!muniEnabled}
        onChange={(e) => onChange('municipality', e.target.value)}>
        <option value="">{muniEnabled ? 'Todos los municipios' : isCanarias ? 'Elija primero la comunidad' : 'Elija primero la provincia'}</option>
        {municipalities.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
      </select>
    </div>
  )
}

export function TendersListPage() {
  const [filters, setFilters] = useState({
    q: '', community: '', province: '', island: '', municipality: '', status: '', deadline: '', budget_min: '', budget_max: '', cpv: '', ordering: 'deadline',
  })
  const [page, setPage] = useState(1)
  const companyId = useSession((s) => s.companyId)
  const params = new URLSearchParams()
  Object.entries(filters).forEach(([k, v]) => { if (v) params.set(k, v) })
  if (page > 1) params.set('page', String(page))
  const set = (k: keyof typeof filters) => (e: { target: { value: string } }) => {
    setPage(1)
    setFilters((f) => ({ ...f, [k]: e.target.value }))
  }
  const setTerritory = (key: TerritoryKey, value: string) => {
    setPage(1)
    setFilters((f) => (key === 'community'
      ? { ...f, community: value, province: '', island: '', municipality: '' }
      : key === 'province' ? { ...f, province: value, municipality: '' }
      : key === 'island' ? { ...f, island: value, municipality: '' } : { ...f, municipality: value }))
  }

  const { data, isLoading, error } = useQuery({
    queryKey: ['tenders', companyId, params.toString()],
    queryFn: async () => (await api.get<{ results: TenderRow[]; count: number } | TenderRow[]>(`/tenders/?${params}`)).data,
  })
  const rows = Array.isArray(data) ? data : data?.results ?? []
  const count = Array.isArray(data) ? data.length : data?.count ?? 0

  return (
    <section>
      <h1 className="mb-4 text-2xl font-semibold">Licitaciones</h1>
      <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <input aria-label="Buscar" placeholder="Buscar por título, órgano o expediente"
          className={inputClass} value={filters.q} onChange={set('q')} />
        <select aria-label="Estado" className={inputClass} value={filters.status} onChange={set('status')}>
          <option value="">Todos los estados</option>
          <option value="open">Abiertas</option>
          <option value="closing">Cierran pronto</option>
          <option value="closed">Cerradas</option>
        </select>
        <select aria-label="Plazo" className={inputClass} value={filters.deadline} onChange={set('deadline')}>
          <option value="">Cualquier plazo</option>
          <option value="hoy">Vence hoy</option>
          <option value="3">Próximos 3 días</option>
          <option value="7">Próximos 7 días</option>
          <option value="15">Próximos 15 días</option>
          <option value="30">Próximos 30 días</option>
        </select>
        <input aria-label="CPV" placeholder="CPV (código o prefijo)" className={inputClass}
          value={filters.cpv} onChange={set('cpv')} />
        <input aria-label="Presupuesto mínimo" type="number" min="0" placeholder="Presupuesto mínimo (€)"
          className={inputClass} value={filters.budget_min} onChange={set('budget_min')} />
        <input aria-label="Presupuesto máximo" type="number" min="0" placeholder="Presupuesto máximo (€)"
          className={inputClass} value={filters.budget_max} onChange={set('budget_max')} />
        <TerritorySelects community={filters.community} province={filters.province} island={filters.island} municipality={filters.municipality} onChange={setTerritory} />
        <select aria-label="Orden" className={inputClass} value={filters.ordering} onChange={set('ordering')}>
          <option value="deadline">Plazo: más próximo primero</option>
          <option value="-deadline">Plazo: más lejano primero</option>
          <option value="published">Publicación: más reciente</option>
          <option value="budget_desc">Presupuesto: mayor primero</option>
          <option value="budget_asc">Presupuesto: menor primero</option>
        </select>
      </div>
      {isLoading && <p>Cargando…</p>}
      {error && <p role="alert" className="text-red-700">{errorMessage(error)}</p>}
      <ul className="divide-y rounded bg-white shadow">
        {rows.map((t) => (
          <li key={t.id} className="p-4">
            <Link to={`/app/licitaciones/${t.id}`} className="font-medium text-emerald-900 underline">{t.title}</Link>
            <p className="text-sm text-slate-600">
              {t.authority?.name} · {t.status_detail || STATUS_LABEL[t.status] || t.status}
              {t.procedure && ` · ${t.procedure}`}
              {t.contract_type_label && ` · ${t.contract_type_label}`}
              {t.province_name && ` · ${t.province_name}`}
              {t.days_left !== null && ` · quedan ${t.days_left} días`}
              {t.budget_without_tax && ` · ${Number(t.budget_without_tax).toLocaleString('es-ES')} € sin IVA`}
            </p>
          </li>
        ))}
      </ul>
      {!isLoading && rows.length === 0 && <p className="mt-4">No hay licitaciones con estos filtros.</p>}
      <Pagination page={page} count={count} onChange={setPage} />
    </section>
  )
}

export function TenderDetailPage() {
  const { id } = useParams()
  const qc = useQueryClient()
  const companyId = useSession((s) => s.companyId)
  const [note, setNote] = useState('')

  const { data: t, error } = useQuery({
    queryKey: ['tender', id, companyId],
    queryFn: async () => (await api.get(`/tenders/${id}/`)).data,
  })
  const { data: criteria = [] } = useQuery({
    queryKey: ['tender-criteria', id],
    queryFn: async () => (await api.get(`/tenders/${id}/criteria/`)).data,
  })
  const { data: requirements = [] } = useQuery({
    queryKey: ['tender-requirements', id],
    queryFn: async () => (await api.get(`/tenders/${id}/requirements/`)).data,
  })

  const save = useMutation({
    mutationFn: (saved: boolean) => api.request({ url: `/tenders/${id}/save/`, method: saved ? 'post' : 'delete' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['tender', id] }),
  })
  const discard = useMutation({
    mutationFn: (discarded: boolean) => api.request({ url: `/tenders/${id}/discard/`, method: discarded ? 'post' : 'delete' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['tender', id] }),
  })
  const sendFeedback = useMutation({
    mutationFn: (feedback: string) => api.post(`/tenders/${id}/feedback/`, { feedback }),
    onSuccess: () => { setNote('Gracias. Su valoración se ha guardado.') },
  })

  if (error) return <p role="alert" className="text-red-700">{errorMessage(error)}</p>
  if (!t) return <p>Cargando…</p>
  const state = t.company_state

  return (
    <article className="max-w-3xl space-y-6">
      <Link to="/app/licitaciones" className="text-sm underline">← Volver al listado</Link>
      <h1 className="text-2xl font-semibold">{t.title}</h1>
      <p className="text-slate-600">{t.authority?.name} · Expediente {t.file_number}{t.province_name ? ` · ${t.province_name}` : ''}</p>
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
          <dt>Tipo</dt><dd>{t.process?.tipo ?? t.contract_type_label ?? t.contract_type}</dd>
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
          <dt>CPV principal</dt><dd>{t.cpv_main || '—'}</dd>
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
            <dt>Número de licitadores</dt><dd>{t.award.bidders_count ?? '—'}</dd>
          </dl>
        </section>
      )}
      {t.description && <p>{t.description}</p>}

      {state && (
        <div className="flex flex-wrap gap-3">
          <button className={buttonClass} onClick={() => save.mutate(!state.saved)}>
            {state.saved ? 'Quitar de guardadas' : 'Guardar'}
          </button>
          <button className="rounded border px-4 py-2" onClick={() => discard.mutate(!state.discarded)}>
            {state.discarded ? 'Restaurar' : 'Descartar'}
          </button>
        </div>
      )}

      <section>
        <h2 className="mb-2 text-lg font-semibold">Proceso para entrar en la licitación</h2>
        <ol className="list-decimal space-y-1 pl-6 text-sm">
          <li>Guarde la licitación y revise el pliego (documentos abajo).</li>
          <li>Abra el análisis para ver requisitos y criterios.</li>
          <li>Prepare la memoria técnica por secciones.</li>
          <li>Compruebe el plazo de presentación y envíe la oferta antes de la fecha.</li>
        </ol>
      </section>

      <section>
        <h2 className="mb-2 text-lg font-semibold">Documentos del pliego</h2>
        <DocumentLinks id={id!} />
      </section>

      <section>
        <h2 className="mb-2 text-lg font-semibold">Requisitos</h2>
        <ul className="list-disc pl-6">
          {requirements.map((r: { id: number; text: string; mandatory: boolean }) => (
            <li key={r.id}>{r.text}{r.mandatory && <strong> (obligatorio)</strong>}</li>
          ))}
        </ul>
        {requirements.length === 0 && <p>Sin requisitos registrados.</p>}
      </section>

      <section>
        <h2 className="mb-2 text-lg font-semibold">Criterios de valoración</h2>
        <ul className="list-disc pl-6">
          {criteria.map((c: { id: number; name: string; max_points: string | null }) => (
            <li key={c.id}>{c.name}{c.max_points && ` (${c.max_points} puntos)`}</li>
          ))}
        </ul>
        {criteria.length === 0 && <p>Sin criterios registrados.</p>}
      </section>

      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Valorar esta licitación</h2>
        <input aria-label="Motivo" className={inputClass} placeholder="Ej.: muy buena para nuestro sector"
          value={note} onChange={(e) => setNote(e.target.value)} />
        <div className="flex gap-2">
          <button className="rounded border px-3 py-1" onClick={() => sendFeedback.mutate('relevant')}>Me interesa</button>
          <button className="rounded border px-3 py-1" onClick={() => sendFeedback.mutate('not_interested')}>No me interesa</button>
        </div>
      </section>
    </article>
  )
}
