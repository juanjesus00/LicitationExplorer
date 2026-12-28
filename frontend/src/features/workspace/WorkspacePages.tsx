import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, errorMessage } from '../../lib/api'
import { useSession } from '../../lib/session'
import { buttonClass, inputClass } from '../auth/AuthPages'

type TenderRow = {
  id: number
  title: string
  status: string
  authority: { name: string } | null
  submission_deadline: string | null
  days_left: number | null
}
type Analysis = { id: number; tender: number; status: string }

function useRows<T>(key: string, url: string, enabled = true) {
  const companyId = useSession((s) => s.companyId)
  const q = useQuery({
    queryKey: [key, companyId],
    enabled: enabled && companyId !== null,
    queryFn: async () => (await api.get<{ results?: T[] } | T[]>(url)).data,
  })
  const rows: T[] = Array.isArray(q.data) ? q.data : q.data?.results ?? []
  return { rows, isLoading: q.isLoading, error: q.error }
}

function NeedCompany() {
  return <p>Seleccione una empresa.</p>
}

// Licitaciones guardadas por la empresa activa.
export function SavedTendersPage() {
  const companyId = useSession((s) => s.companyId)
  const { rows, isLoading, error } = useRows<TenderRow>('saved-tenders', '/tenders/?saved=true')
  if (companyId === null) return <NeedCompany />
  return (
    <section className="max-w-3xl space-y-4">
      <h1 className="text-2xl font-semibold">Licitaciones guardadas</h1>
      {isLoading && <p>Cargando…</p>}
      {error && <p role="alert" className="text-red-700">{errorMessage(error)}</p>}
      <ul className="divide-y rounded bg-white shadow">
        {rows.map((t) => (
          <li key={t.id} className="p-4">
            <Link to={`/app/licitaciones/${t.id}`} className="font-medium text-emerald-900 underline">{t.title}</Link>
            <p className="text-sm text-slate-600">{t.authority?.name}{t.days_left !== null && ` · quedan ${t.days_left} días`}</p>
          </li>
        ))}
      </ul>
      {!isLoading && rows.length === 0 && <p>No hay licitaciones guardadas.</p>}
    </section>
  )
}

// Plazos de entrega de las licitaciones guardadas, ordenados por fecha.
export function CalendarPage() {
  const companyId = useSession((s) => s.companyId)
  const { rows, isLoading, error } = useRows<TenderRow>('calendar', '/tenders/?saved=true&ordering=deadline')
  if (companyId === null) return <NeedCompany />
  const dated = rows.filter((t) => t.submission_deadline)
  const byDay = dated.reduce<Record<string, TenderRow[]>>((acc, t) => {
    const day = t.submission_deadline!.slice(0, 10)
    ;(acc[day] ??= []).push(t)
    return acc
  }, {})
  return (
    <section className="max-w-3xl space-y-4">
      <h1 className="text-2xl font-semibold">Calendario de plazos</h1>
      {isLoading && <p>Cargando…</p>}
      {error && <p role="alert" className="text-red-700">{errorMessage(error)}</p>}
      {Object.entries(byDay).map(([day, items]) => (
        <div key={day} className="rounded bg-white p-4 shadow">
          <h2 className="font-semibold">{new Date(day).toLocaleDateString('es-ES', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}</h2>
          <ul className="mt-2 list-disc pl-5">
            {items.map((t) => <li key={t.id}><Link to={`/app/licitaciones/${t.id}`} className="underline">{t.title}</Link></li>)}
          </ul>
        </div>
      ))}
      {!isLoading && dated.length === 0 && <p>No hay plazos próximos en las licitaciones guardadas.</p>}
    </section>
  )
}

// Memorias técnicas: una por análisis de la empresa activa.
export function MemoriesPage() {
  const companyId = useSession((s) => s.companyId)
  const { rows, isLoading, error } = useRows<Analysis>('memories', '/analyses/')
  if (companyId === null) return <NeedCompany />
  return (
    <section className="max-w-3xl space-y-4">
      <h1 className="text-2xl font-semibold">Memorias técnicas</h1>
      {isLoading && <p>Cargando…</p>}
      {error && <p role="alert" className="text-red-700">{errorMessage(error)}</p>}
      <ul className="divide-y rounded bg-white shadow">
        {rows.map((a) => (
          <li key={a.id} className="p-4">
            <Link to={`/app/memorias/${a.id}`} className="underline">Memoria del análisis {a.id} · licitación {a.tender}</Link>
          </li>
        ))}
      </ul>
      {!isLoading && rows.length === 0 && <p>Aún no hay memorias. Cree un análisis primero.</p>}
    </section>
  )
}

// Perfil de usuario: ver y cambiar el nombre.
function UserProfile() {
  const qc = useQueryClient()
  const { data, isLoading, error } = useQuery({
    queryKey: ['auth-me'],
    queryFn: async () => (await api.get<{ user: { name: string; email: string } }>('/auth/me/')).data.user,
  })
  const [name, setName] = useState('')
  const save = useMutation({
    mutationFn: () => api.patch('/auth/me/', { name }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['auth-me'] }),
  })
  useEffect(() => { if (data) setName(data.name) }, [data])
  if (isLoading) return <p>Cargando perfil…</p>
  if (error) return <p role="alert" className="text-red-700">{errorMessage(error)}</p>
  return (
    <form className="space-y-3 rounded bg-white p-4 shadow" onSubmit={(e) => { e.preventDefault(); save.mutate() }}>
      <h2 className="font-semibold">Mi perfil</h2>
      <p className="text-sm text-slate-600">Email: {data?.email}</p>
      <label className="block text-sm">
        Nombre
        <input className={inputClass + ' mt-1'} value={name} onChange={(e) => setName(e.target.value)} />
      </label>
      <button className={buttonClass} disabled={save.isPending || name.trim().length < 2}>Guardar nombre</button>
      {save.isSuccess && <p className="text-sm text-emerald-800">Nombre guardado.</p>}
    </form>
  )
}

// Ajustes de la cuenta: perfil de usuario y enlaces a las secciones de empresa.
export function SettingsPage() {
  return (
    <section className="max-w-2xl space-y-3">
      <h1 className="text-2xl font-semibold">Configuración</h1>
      <UserProfile />
      <ul className="list-disc space-y-2 pl-5">
        <li><Link to="/app/empresa" className="underline">Perfil de la empresa</Link></li>
        <li><Link to="/app/empresa/documentos" className="underline">Documentos</Link></li>
        <li><Link to="/app/empresa/usuarios" className="underline">Miembros del equipo</Link></li>
        <li><Link to="/app/suscripcion" className="underline">Suscripción</Link></li>
        <li><Link to="/app/alertas" className="underline">Alertas</Link></li>
      </ul>
    </section>
  )
}

// Panel de administración: enlace a la importación de licitaciones.
export function AdminHomePage() {
  return (
    <section className="max-w-2xl space-y-3">
      <h1 className="text-2xl font-semibold">Administración</h1>
      <Link to="/app/admin/importar" className="underline">Importar licitaciones</Link>
    </section>
  )
}
