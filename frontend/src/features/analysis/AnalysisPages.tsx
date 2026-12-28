import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useState } from 'react'
import { api, errorMessage } from '../../lib/api'
import { useSession } from '../../lib/session'
import { buttonClass, inputClass } from '../auth/AuthPages'

type Item = { id: number; requirement: number | null; criterion: number | null; coverage: string; notes: string; evidence: string }
type Task = { id: number; title: string; done: boolean; due_date: string | null }
type Analysis = { id: number; tender: number; status: string; provider: string; items: Item[]; tasks: Task[] }

const COVERAGE = [
  { value: 'unknown', label: 'Sin revisar' },
  { value: 'yes', label: 'Cumple' },
  { value: 'partial', label: 'Cumple en parte' },
  { value: 'no', label: 'No cumple' },
]

// Lista de análisis de la empresa activa. Permite crear uno para una licitación.
export function AnalysesPage() {
  const companyId = useSession((s) => s.companyId)
  const qc = useQueryClient()
  const navigate = useNavigate()
  const [tenderId, setTenderId] = useState('')
  const { data, error } = useQuery({
    queryKey: ['analyses', companyId],
    enabled: companyId !== null,
    queryFn: async () => (await api.get<{ results?: Analysis[] } | Analysis[]>('/analyses/')).data,
  })
  const rows = Array.isArray(data) ? data : data?.results ?? []
  const create = useMutation({
    mutationFn: async () => (await api.post<Analysis>('/analyses/', { tender: Number(tenderId) })).data,
    onSuccess: (a) => { qc.invalidateQueries({ queryKey: ['analyses', companyId] }); navigate(`/app/analisis/${a.id}`) },
    onError: (err) => alert(errorMessage(err)),
  })
  if (companyId === null) return <p>Seleccione una empresa.</p>
  return (
    <section className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold">Análisis de pliegos</h1>
      <form onSubmit={(e) => { e.preventDefault(); create.mutate() }} className="flex gap-3">
        <input aria-label="Número de licitación" className={`${inputClass} max-w-xs`} placeholder="ID de la licitación"
          value={tenderId} onChange={(e) => setTenderId(e.target.value)} />
        <button type="submit" className={buttonClass} disabled={!tenderId}>Crear análisis</button>
      </form>
      {error && <p role="alert" className="text-red-700">{errorMessage(error)}</p>}
      <ul className="divide-y rounded bg-white shadow">
        {rows.map((a) => (
          <li key={a.id} className="p-4">
            <Link to={`/app/analisis/${a.id}`} className="underline">Análisis {a.id} · licitación {a.tender}</Link>
            <span className="ml-2 text-sm text-slate-600">{a.status}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}

// Matriz de cumplimiento y tareas de un análisis.
export function AnalysisDetailPage() {
  const { id } = useParams()
  const companyId = useSession((s) => s.companyId)
  const qc = useQueryClient()
  const [taskTitle, setTaskTitle] = useState('')
  const key = ['analysis', id, companyId]
  const { data: a, error } = useQuery({
    queryKey: key,
    queryFn: async () => (await api.get<Analysis>(`/analyses/${id}/`)).data,
  })
  const updateItem = useMutation({
    mutationFn: ({ itemId, body }: { itemId: number; body: Partial<Item> }) =>
      api.patch(`/analyses/${id}/items/${itemId}/`, body),
    onSuccess: () => qc.invalidateQueries({ queryKey: key }),
  })
  const { data: preview, refetch: loadPreview, isFetching: previewLoading } = useQuery({
    queryKey: ['analysis-summary', id, companyId],
    enabled: false,
    queryFn: async () => (await api.get<{ demo: boolean; summary: string }>(`/analyses/${id}/summary/`)).data,
  })
  const addTask = useMutation({
    mutationFn: (title: string) => api.post(`/analyses/${id}/tasks/`, { title }),
    onSuccess: () => { setTaskTitle(''); qc.invalidateQueries({ queryKey: key }) },
  })

  if (error) return <p role="alert" className="text-red-700">{errorMessage(error)}</p>
  if (!a) return <p>Cargando…</p>
  return (
    <article className="max-w-4xl space-y-6">
      <Link to="/app/analisis" className="text-sm underline">← Volver a análisis</Link>
      <h1 className="text-2xl font-semibold">Matriz de cumplimiento</h1>
      <p className="text-sm text-slate-600">Proveedor: {a.provider} (modo demo)</p>
      <section className="space-y-2 rounded bg-white p-4 shadow">
        <h2 className="font-semibold">Vista previa del resumen (IA)</h2>
        <button className="rounded border px-3 py-1 text-sm" onClick={() => loadPreview()} disabled={previewLoading}>
          {previewLoading ? 'Generando…' : 'Generar vista previa'}
        </button>
        {preview && <p className="text-sm">{preview.summary}</p>}
      </section>
      <table className="w-full bg-white text-sm shadow">
        <thead className="text-left">
          <tr><th className="p-2">Punto</th><th>Estado</th><th>Notas</th></tr>
        </thead>
        <tbody>
          {a.items.map((it) => (
            <tr key={it.id} className="border-t align-top">
              <td className="p-2">{it.evidence || `Requisito ${it.requirement ?? it.criterion}`}</td>
              <td>
                <select aria-label="Cumplimiento" className={inputClass} value={it.coverage}
                  onChange={(e) => updateItem.mutate({ itemId: it.id, body: { coverage: e.target.value } })}>
                  {COVERAGE.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
                </select>
              </td>
              <td>
                <input aria-label="Notas" className={inputClass} defaultValue={it.notes}
                  onBlur={(e) => { if (e.target.value !== it.notes) updateItem.mutate({ itemId: it.id, body: { notes: e.target.value } }) }} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <section className="space-y-3">
        <h2 className="text-lg font-semibold">Tareas</h2>
        <form onSubmit={(e) => { e.preventDefault(); if (taskTitle) addTask.mutate(taskTitle) }} className="flex gap-3">
          <input aria-label="Nueva tarea" className={`${inputClass} max-w-md`} value={taskTitle}
            onChange={(e) => setTaskTitle(e.target.value)} placeholder="Nueva tarea" />
          <button type="submit" className={buttonClass}>Añadir</button>
        </form>
        <ul className="space-y-1">
          {a.tasks.map((t) => <li key={t.id}>{t.done ? '✔' : '○'} {t.title}</li>)}
        </ul>
      </section>
    </article>
  )
}
