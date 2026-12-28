import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api, errorMessage } from '../../lib/api'
import { useSession } from '../../lib/session'
import { buttonClass } from '../auth/AuthPages'

type Card = { tender_id: number; title: string; submission_deadline: string | null; notes: string }
type Column = { stage: string; label: string; cards: Card[] }
type Plan = { code: string; name: string; price_month: number; alerts: number; memories: number; analyses: number }
type Summary = { plan: string; name: string; limits: Record<string, number> }

const STAGES = ['studying', 'preparing', 'submitted']

// Pipeline Kanban. Mover una tarjeta usa los botones de cada columna (sin arrastrar).
export function PipelinePage() {
  const qc = useQueryClient()
  const companyId = useSession((s) => s.companyId)
  const key = ['kanban', companyId]
  const { data, error } = useQuery({
    queryKey: key,
    enabled: companyId !== null,
    queryFn: async () => (await api.get<{ columns: Column[] }>(`/companies/${companyId}/kanban/`)).data,
  })
  const move = useMutation({
    mutationFn: ({ tenderId, pipeline }: { tenderId: number; pipeline: string }) =>
      api.patch(`/tenders/${tenderId}/pipeline/`, { pipeline }),
    onSuccess: () => qc.invalidateQueries({ queryKey: key }),
  })

  if (companyId === null) return <p>Seleccione una empresa.</p>
  if (error) return <p role="alert" className="text-red-700">{errorMessage(error)}</p>
  if (!data) return <p>Cargando…</p>
  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold">Pipeline</h1>
      <div className="grid gap-4 md:grid-cols-3">
        {data.columns.map((col) => (
          <div key={col.stage} className="rounded bg-slate-100 p-3">
            <h2 className="mb-2 font-semibold">{col.label} ({col.cards.length})</h2>
            <ul className="space-y-2">
              {col.cards.map((c) => (
                <li key={c.tender_id} className="rounded bg-white p-3 shadow">
                  <Link to={`/app/licitaciones/${c.tender_id}`} className="underline">{c.title}</Link>
                  <div className="mt-2 flex flex-wrap gap-1 text-xs">
                    {STAGES.filter((s) => s !== col.stage).map((s) => (
                      <button key={s} className="rounded border px-2 py-1"
                        onClick={() => move.mutate({ tenderId: c.tender_id, pipeline: s })}>
                        Mover a {s === 'studying' ? 'estudio' : s === 'preparing' ? 'preparando' : 'presentada'}
                      </button>
                    ))}
                  </div>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </section>
  )
}

// Plan actual y cambio de plan (simulado, sin cobro).
export function SubscriptionPage() {
  const qc = useQueryClient()
  const companyId = useSession((s) => s.companyId)
  const key = ['subscription', companyId]
  const { data: summary } = useQuery({
    queryKey: key,
    enabled: companyId !== null,
    queryFn: async () => (await api.get<Summary>(`/companies/${companyId}/subscription/`)).data,
  })
  const change = useMutation({
    mutationFn: (plan: string) => api.post<Summary>(`/companies/${companyId}/subscription/`, { plan }),
    onSuccess: () => qc.invalidateQueries({ queryKey: key }),
  })
  if (companyId === null) return <p>Seleccione una empresa.</p>
  if (!summary) return <p>Cargando…</p>
  return (
    <section className="max-w-xl space-y-4">
      <h1 className="text-2xl font-semibold">Suscripción</h1>
      <p>Plan actual: <strong>{summary.name}</strong> (cambio simulado, sin cobro)</p>
      <div className="flex gap-3">
        {(['free', 'pro'] as const).map((p) => (
          <button key={p} className={buttonClass} disabled={summary.plan === p || change.isPending}
            onClick={() => change.mutate(p)}>
            {p === 'free' ? 'Usar plan gratuito' : 'Cambiar a Profesional'}
          </button>
        ))}
      </div>
    </section>
  )
}

// Página pública de planes (no requiere sesión).
export function PlansPage() {
  const { data: plans = [], error } = useQuery({
    queryKey: ['plans'],
    queryFn: async () => (await api.get<Plan[]>('/billing/plans/')).data,
  })
  return (
    <main className="mx-auto max-w-3xl p-8">
      <h1 className="mb-6 text-3xl font-semibold">Planes</h1>
      {error && <p role="alert" className="text-red-700">{errorMessage(error)}</p>}
      <div className="grid gap-4 md:grid-cols-2">
        {plans.map((p) => (
          <div key={p.code} className="rounded bg-white p-6 shadow">
            <h2 className="text-xl font-semibold">{p.name}</h2>
            <p className="my-2 text-2xl">{p.price_month} € / mes</p>
            <ul className="list-disc pl-5 text-sm">
              <li>{p.alerts} alertas</li><li>{p.memories} memorias técnicas</li><li>{p.analyses} análisis</li>
            </ul>
          </div>
        ))}
      </div>
      <Link to="/registro" className="mt-6 inline-block underline">Crear cuenta</Link>
    </main>
  )
}
