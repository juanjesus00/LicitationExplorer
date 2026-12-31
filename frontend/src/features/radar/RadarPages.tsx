import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Link } from 'react-router-dom'
import { api, errorMessage } from '../../lib/api'
import { useSession } from '../../lib/session'
import { Field, buttonClass, inputClass } from '../auth/AuthPages'
import { TerritorySelects, type TerritoryKey } from '../tenders/TenderPages'

type Match = {
  tender_id: number; title: string; authority: string; total: number
  budget_without_tax: string | null; submission_deadline: string | null
  reasons: string[]; risks: string[]
}

type Dashboard = {
  radar_total: number; high_fit: number; closing_soon: number; saved: number
  unread_notifications: number; radar_needs_update: boolean
}

export function DashboardPage() {
  const companyId = useSession((s) => s.companyId)
  const { data, error } = useQuery({
    queryKey: ['dashboard', companyId],
    enabled: companyId !== null,
    queryFn: async () => (await api.get<Dashboard>(`/companies/${companyId}/dashboard/`)).data,
  })
  if (companyId === null) return <p>Seleccione una empresa para ver el panel.</p>
  if (error) return <p role="alert" className="text-red-700">{errorMessage(error)}</p>
  if (!data) return <p>Cargando…</p>

  const cards = [
    ['Licitaciones en el radar', data.radar_total],
    ['Encaje alto', data.high_fit],
    ['Cierran en 7 días', data.closing_soon],
    ['Guardadas', data.saved],
    ['Notificaciones sin leer', data.unread_notifications],
  ] as const
  return (
    <section className="space-y-6">
      <h1 className="text-2xl font-semibold">Panel</h1>
      {data.radar_needs_update && (
        <p className="rounded bg-amber-100 p-3">Ha cambiado el perfil. Pulse “Recalcular” en recomendadas.</p>
      )}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-5">
        {cards.map(([label, value]) => (
          <div key={label} className="rounded bg-white p-4 shadow">
            <p className="text-sm text-slate-600">{label}</p>
            <p className="text-3xl font-semibold">{value}</p>
          </div>
        ))}
      </div>
      <Link to="/app/recomendadas" className="underline">Ver recomendadas</Link>
    </section>
  )
}

export function RecommendationsPage() {
  const qc = useQueryClient()
  const companyId = useSession((s) => s.companyId)
  const [territory, setTerritory] = useState({ community: '', province: '', island: '', municipality: '' })
  const params = new URLSearchParams(Object.entries(territory).filter(([, v]) => v))
  const { data, isLoading, error } = useQuery({
    queryKey: ['recommendations', companyId, params.toString()],
    enabled: companyId !== null,
    queryFn: async () => (await api.get<{ results?: Match[] } | Match[]>(`/companies/${companyId}/recommendations/?${params}`)).data,
  })
  const changeTerritory = (key: TerritoryKey, value: string) =>
    setTerritory((t) => (key === 'community'
      ? { community: value, province: '', island: '', municipality: '' }
      : key === 'province' ? { ...t, province: value, municipality: '' }
      : key === 'island' ? { ...t, island: value, municipality: '' } : { ...t, municipality: value }))
  const recalc = useMutation({
    mutationFn: () => api.post(`/companies/${companyId}/recommendations/recalculate/`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['recommendations', companyId] }),
  })
  if (companyId === null) return <p>Seleccione una empresa.</p>
  const rows = Array.isArray(data) ? data : data?.results ?? []

  return (
    <section>
      <div className="mb-4 space-y-2">
        <h1 className="text-2xl font-semibold">Recomendadas</h1>
        <button className="w-auto rounded-md bg-emerald-800 px-4 py-2 font-medium text-white transition hover:bg-emerald-900 disabled:cursor-not-allowed disabled:opacity-50"
          onClick={() => recalc.mutate()} disabled={recalc.isPending}>Recalcular</button>
      </div>
      <div className="mb-4 grid gap-3 sm:grid-cols-2">
        <TerritorySelects community={territory.community} province={territory.province} island={territory.island} municipality={territory.municipality} onChange={changeTerritory} />
      </div>
      {isLoading && <p>Cargando…</p>}
      {error && <p role="alert" className="text-red-700">{errorMessage(error)}</p>}
      <ul className="space-y-3">
        {rows.map((m) => (
          <li key={m.tender_id} className="rounded bg-white p-4 shadow">
            <div className="flex items-start justify-between gap-4">
              <Link to={`/app/licitaciones/${m.tender_id}`} className="font-medium text-emerald-900 underline">{m.title}</Link>
              <span className="whitespace-nowrap rounded bg-emerald-100 px-2 py-1 font-semibold">{m.total} / 100</span>
            </div>
            <p className="text-sm text-slate-600">{m.authority}</p>
            {m.reasons.length > 0 && <p className="mt-2 text-sm">Motivos: {m.reasons.join('; ')}</p>}
            {m.risks.length > 0 && <p className="text-sm text-amber-800">Riesgos: {m.risks.join('; ')}</p>}
          </li>
        ))}
      </ul>
      {!isLoading && rows.length === 0 && <p>No hay recomendaciones. Complete el perfil y pulse “Recalcular”.</p>}
    </section>
  )
}

const alertSchema = z.object({
  name: z.string().min(2, 'Escriba un nombre'),
  min_fit: z.coerce.number().min(0, 'Entre 0 y 100').max(100, 'Entre 0 y 100'),
  frequency: z.enum(['daily', 'weekly']),
})

export function AlertsPage() {
  const qc = useQueryClient()
  const companyId = useSession((s) => s.companyId)
  const { data: alerts = [] } = useQuery({
    queryKey: ['alerts', companyId],
    enabled: companyId !== null,
    queryFn: async () => (await api.get<{ id: number; name: string; min_fit: number; frequency: string; is_active: boolean }[]>(
      `/alerts/?company=${companyId}`)).data,
  })
  const { register, handleSubmit, reset, formState: { errors } } = useForm({
    resolver: zodResolver(alertSchema),
    defaultValues: { name: '', min_fit: 60, frequency: 'daily' as const },
  })
  const create = useMutation({
    mutationFn: (v: z.infer<typeof alertSchema>) => api.post(`/alerts/?company=${companyId}`, { ...v, filters: {}, channel: 'internal', mode: 'new' }),
    onSuccess: () => { reset(); qc.invalidateQueries({ queryKey: ['alerts', companyId] }) },
  })
  const toggle = useMutation({
    mutationFn: ({ id, active }: { id: number; active: boolean }) => api.post(`/alerts/${id}/${active ? 'pause' : 'resume'}/`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['alerts', companyId] }),
  })

  if (companyId === null) return <p>Seleccione una empresa.</p>
  return (
    <section className="max-w-2xl space-y-6">
      <h1 className="text-2xl font-semibold">Alertas</h1>
      <form onSubmit={handleSubmit((v) => create.mutate(v))} className="grid gap-3 rounded bg-white p-4 shadow" noValidate>
        <Field label="Nombre" id="a-name" error={errors.name?.message}>
          <input id="a-name" className={inputClass} {...register('name')} />
        </Field>
        <Field label="Encaje mínimo (0-100)" id="a-fit" error={errors.min_fit?.message}>
          <input id="a-fit" type="number" className={inputClass} {...register('min_fit')} />
        </Field>
        <Field label="Frecuencia" id="a-freq">
          <select id="a-freq" className={inputClass} {...register('frequency')}>
            <option value="daily">Diaria</option>
            <option value="weekly">Semanal</option>
          </select>
        </Field>
        <button type="submit" className={buttonClass}>Crear alerta</button>
      </form>
      <ul className="divide-y rounded bg-white shadow">
        {alerts.map((a) => (
          <li key={a.id} className="flex items-center justify-between p-4">
            <span>{a.name} · encaje ≥ {a.min_fit} · {a.is_active ? 'activa' : 'en pausa'}</span>
            <button className="text-sm underline" onClick={() => toggle.mutate({ id: a.id, active: a.is_active })}>
              {a.is_active ? 'Pausar' : 'Reanudar'}
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}
