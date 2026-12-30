import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { api, errorMessage } from '../../lib/api'
import { useSession } from '../../lib/session'
import { buttonClass, inputClass } from '../auth/AuthPages'

type TenderDoc = { id: number; doc_type: string; title: string; official_url: string }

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
    <ul className="list-disc space-y-1 pl-6 text-sm">
      {available.map((d) => (
        <li key={d.id}>
          <a className="underline" href={d.official_url} target="_blank" rel="noreferrer">{d.title || d.doc_type}</a>
        </li>
      ))}
    </ul>
  )
}

type TenderRow = {
  id: number
  title: string
  status: string
  authority: { name: string } | null
  budget_without_tax: string | null
  submission_deadline: string | null
  days_left: number | null
  company_state: { saved: boolean; discarded: boolean; pipeline: string } | null
}

const STATUS_LABEL: Record<string, string> = { open: 'Abierta', closing: 'Cierra pronto', closed: 'Cerrada' }

export type TerritoryValues = { community: string; island: string; municipality: string }

// Minúsculas y sin acentos para comparar nombres de municipio.
function plain(text: string) {
  return text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim()
}

// Filtro de territorio:
// - Canarias: comunidad -> isla -> municipio.
// - Resto (península, Baleares, Ceuta y Melilla): comunidad -> municipio/ciudad
//   (selector si hay pocos; buscador con sugerencias si hay muchos).
// Al cambiar la comunidad se limpian isla y municipio; al cambiar la isla se limpia el municipio.
export function TerritorySelects({ community, island, municipality, onChange }: {
  community: string; island: string; municipality: string
  onChange: (key: 'community' | 'island' | 'municipality', value: string) => void
}) {
  const { data: communities = [] } = useQuery({
    queryKey: ['territory-communities'],
    queryFn: async () => (await api.get<{ id: number; name: string }[]>('/territories/autonomous-communities/')).data,
  })
  const selectedCommunity = communities.find((c) => String(c.id) === community)
  const isCanarias = selectedCommunity?.name === 'Canarias'
  const { data: islands = [] } = useQuery({
    queryKey: ['territory-islands', community],
    enabled: !!community && isCanarias,
    queryFn: async () => (await api.get<{ id: number; name: string; province: number }[]>(
      `/territories/islands/?community=${community}`)).data,
  })
  const muniQuery = new URLSearchParams()
  if (island) muniQuery.set('island', island)
  else if (community) muniQuery.set('community', community)
  const { data: municipalities = [] } = useQuery({
    queryKey: ['territory-municipalities', muniQuery.toString()],
    enabled: !!community,
    queryFn: async () => (await api.get<{ id: number; name: string }[]>(
      `/territories/municipalities/?${muniQuery}`)).data,
  })
  const [cityText, setCityText] = useState('')
  // Sincronizar el texto del buscador con el municipio seleccionado.
  useEffect(() => {
    if (!municipality) { setCityText(''); return }
    const found = municipalities.find((m) => String(m.id) === municipality)
    setCityText(found ? found.name : '')
  }, [municipality, municipalities])
  const useSelect = municipalities.length > 0 && municipalities.length <= 250
  const pickCity = (text: string) => {
    setCityText(text)
    const match = municipalities.find((m) => plain(m.name) === plain(text))
    onChange('municipality', match ? String(match.id) : '')
  }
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
      {!community ? (
        <input aria-label="Municipio o ciudad" className={inputClass} disabled
          placeholder="Elija primero la comunidad" />
      ) : useSelect ? (
        <select aria-label="Municipio o ciudad" className={inputClass} value={municipality}
          onChange={(e) => onChange('municipality', e.target.value)}>
          <option value="">{isCanarias ? 'Todos los municipios' : 'Todos los municipios/ciudades'}</option>
          {municipalities.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
        </select>
      ) : (
        <>
          <input aria-label="Municipio o ciudad" className={inputClass} list="territory-municipalities-list"
            placeholder="Buscar municipio o ciudad" value={cityText}
            onChange={(e) => pickCity(e.target.value)} />
          <datalist id="territory-municipalities-list">
            {municipalities.map((m) => <option key={m.id} value={m.name} />)}
          </datalist>
        </>
      )}
    </div>
  )
}

export function TendersListPage() {
  const [filters, setFilters] = useState({
    q: '', community: '', island: '', municipality: '', status: '', deadline: '', budget_min: '', budget_max: '', cpv: '', ordering: 'deadline',
  })
  const companyId = useSession((s) => s.companyId)
  const params = new URLSearchParams()
  Object.entries(filters).forEach(([k, v]) => { if (v) params.set(k, v) })
  const set = (k: keyof typeof filters) => (e: { target: { value: string } }) =>
    setFilters((f) => ({ ...f, [k]: e.target.value }))
  const setTerritory = (key: 'community' | 'island' | 'municipality', value: string) =>
    setFilters((f) => (key === 'community'
      ? { ...f, community: value, island: '', municipality: '' }
      : key === 'island' ? { ...f, island: value, municipality: '' } : { ...f, municipality: value }))

  const { data, isLoading, error } = useQuery({
    queryKey: ['tenders', companyId, params.toString()],
    queryFn: async () => (await api.get<{ results: TenderRow[] } | TenderRow[]>(`/tenders/?${params}`)).data,
  })
  const rows = Array.isArray(data) ? data : data?.results ?? []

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
        <TerritorySelects community={filters.community} island={filters.island} municipality={filters.municipality} onChange={setTerritory} />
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
              {t.authority?.name} · {STATUS_LABEL[t.status] ?? t.status}
              {t.days_left !== null && ` · quedan ${t.days_left} días`}
              {t.budget_without_tax && ` · ${Number(t.budget_without_tax).toLocaleString('es-ES')} € sin IVA`}
            </p>
          </li>
        ))}
      </ul>
      {!isLoading && rows.length === 0 && <p className="mt-4">No hay licitaciones con estos filtros.</p>}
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
      <p className="text-slate-600">{t.authority?.name} · Expediente {t.file_number}</p>
      <dl className="grid grid-cols-2 gap-3 rounded bg-white p-4 shadow">
        <dt>Estado</dt><dd>{STATUS_LABEL[t.status] ?? t.status}</dd>
        <dt>Plazo de presentación</dt><dd>{t.submission_deadline ? new Date(t.submission_deadline).toLocaleString('es-ES') : '—'}</dd>
        <dt>Presupuesto sin IVA</dt><dd>{t.budget_without_tax ? `${Number(t.budget_without_tax).toLocaleString('es-ES')} €` : '—'}</dd>
        <dt>Tipo de contrato</dt><dd>{t.contract_type}</dd>
      </dl>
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
