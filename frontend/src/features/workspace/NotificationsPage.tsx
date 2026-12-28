import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api, errorMessage } from '../../lib/api'

type Notification = {
  id: number
  title: string
  body: string
  link: string
  read_at: string | null
  created_at: string
}

export function NotificationsPage() {
  const qc = useQueryClient()
  const { data, isLoading, error } = useQuery({
    queryKey: ['notifications'],
    queryFn: async () => (await api.get<{ results: Notification[] } | Notification[]>('/notifications/')).data,
  })
  const rows = Array.isArray(data) ? data : data?.results ?? []

  const markRead = useMutation({
    mutationFn: (id: number) => api.patch(`/notifications/${id}/read/`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notifications'] }),
  })

  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold">Notificaciones</h1>
      {isLoading && <p>Cargando…</p>}
      {error && <p role="alert" className="text-red-700">{errorMessage(error)}</p>}
      <ul className="divide-y rounded bg-white shadow">
        {rows.map((n) => (
          <li key={n.id} className={`flex items-start justify-between gap-4 p-4 ${n.read_at ? 'text-slate-500' : ''}`}>
            <div>
              {n.link ? <Link to={n.link} className="font-medium underline">{n.title}</Link> : <p className="font-medium">{n.title}</p>}
              {n.body && <p className="text-sm">{n.body}</p>}
              <p className="text-xs text-slate-500">{new Date(n.created_at).toLocaleString('es-ES')}</p>
            </div>
            {!n.read_at && (
              <button className="shrink-0 rounded border px-3 py-1 text-sm" onClick={() => markRead.mutate(n.id)}>
                Marcar como leída
              </button>
            )}
          </li>
        ))}
      </ul>
      {!isLoading && rows.length === 0 && <p>No tiene notificaciones.</p>}
    </section>
  )
}
