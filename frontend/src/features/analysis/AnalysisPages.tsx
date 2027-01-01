import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { api, errorMessage } from '../../lib/api'
import { useSession } from '../../lib/session'
import { buttonClass, inputClass } from '../auth/AuthPages'
import { FileDrop } from '../../components/FileDrop'

type Item = { id: number; requirement: number | null; criterion: number | null; coverage: string; notes: string; evidence: string }
type Task = { id: number; title: string; done: boolean; due_date: string | null }
type Analysis = { id: number; tender: number; status: string; provider: string; items: Item[]; tasks: Task[]; has_ppt?: boolean; ai_active?: boolean; needs_ppt?: boolean; ppt_name?: string }
type Preview = { demo: boolean; summary: string; provider: string; ai_active?: boolean; needs_ppt?: boolean; has_ppt?: boolean; message?: string }
type AiConfig = { provider: string; has_api_key: boolean; global_provider?: string; global_configured?: boolean }

const COVERAGE = [
  { value: 'unknown', label: 'Sin revisar' },
  { value: 'yes', label: 'Cumple' },
  { value: 'partial', label: 'Cumple en parte' },
  { value: 'no', label: 'No cumple' },
]

// Aviso de confirmación con el estilo de la app para acciones destructivas.
function ConfirmDelete({ title, detail, pending, onCancel, onConfirm }: {
  title: string; detail: string; pending: boolean; onCancel: () => void; onConfirm: () => void
}) {
  useEffect(() => {
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape' && !pending) onCancel() }
    window.addEventListener('keydown', onKey)
    return () => { document.body.style.overflow = prev; window.removeEventListener('keydown', onKey) }
  }, [pending, onCancel])
  return createPortal(
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-900/60 p-4"
      style={{ position: 'fixed', top: 0, right: 0, bottom: 0, left: 0, width: '100vw', height: '100dvh' }}
      role="dialog" aria-modal="true" aria-labelledby="confirm-delete-title">
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-5 shadow-xl">
        <h2 id="confirm-delete-title" className="text-lg font-semibold text-slate-900">{title}</h2>
        <p className="mt-2 text-sm text-slate-600">{detail}</p>
        <div className="mt-5 flex justify-end gap-2">
          <button type="button" onClick={onCancel} disabled={pending}
            className="rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-700 hover:bg-slate-50">
            Cancelar
          </button>
          <button type="button" onClick={onConfirm} disabled={pending}
            className="rounded-md bg-red-600 px-3 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-60">
            {pending ? 'Eliminando…' : 'Sí, eliminar'}
          </button>
        </div>
      </div>
    </div>,
    document.body,
  )
}

// Lista de análisis de la empresa activa. Permite crear uno para una licitación.
export function AnalysesPage() {
  const companyId = useSession((s) => s.companyId)
  const qc = useQueryClient()
  const navigate = useNavigate()
  const [tenderId, setTenderId] = useState('')
  const [confirmId, setConfirmId] = useState<number | null>(null)
  const [listError, setListError] = useState('')
  const { data, error } = useQuery({
    queryKey: ['analyses', companyId],
    enabled: companyId !== null,
    queryFn: async () => (await api.get<{ results?: Analysis[] } | Analysis[]>('/analyses/')).data,
  })
  const rows = Array.isArray(data) ? data : data?.results ?? []
  const { data: aiCfg } = useQuery({
    queryKey: ['ai-config', companyId],
    enabled: companyId !== null,
    queryFn: async () => (await api.get<AiConfig>(`/companies/${companyId}/ai-config/`)).data,
  })
  const aiActive = aiCfg
    ? ['openai', 'google', 'anthropic'].includes(aiCfg.provider)
      ? aiCfg.has_api_key
      : aiCfg.provider === 'inherit' && Boolean(aiCfg.global_configured)
    : false
  const create = useMutation({
    mutationFn: async () => (await api.post<Analysis>('/analyses/', { tender: Number(tenderId) })).data,
    onSuccess: (a) => { qc.invalidateQueries({ queryKey: ['analyses', companyId] }); navigate(`/app/analisis/${a.id}`) },
    onError: (err) => alert(errorMessage(err)),
  })
  const remove = useMutation({
    mutationFn: (id: number) => api.delete(`/analyses/${id}/`),
    onSuccess: () => { setConfirmId(null); qc.invalidateQueries({ queryKey: ['analyses', companyId] }) },
    onError: (err) => { setConfirmId(null); setListError(errorMessage(err)) },
  })
  if (companyId === null) return <p>Seleccione una empresa.</p>
  return (
    <section className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold">Análisis de pliegos</h1>
      {aiCfg && !aiActive && (
        <p className="rounded border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
          La IA no está activa. Para analizar el PPT con IA, actívela en Mi empresa. Mientras tanto verá un resumen de demo.
        </p>
      )}
      {aiCfg && aiActive && (
        <p className="rounded border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900">
          IA activa ({aiCfg.provider === 'inherit' ? aiCfg.global_provider : aiCfg.provider}). Al analizar se pedirá el PPT si la licitación no lo trae.
        </p>
      )}
      <form onSubmit={(e) => { e.preventDefault(); create.mutate() }} className="flex gap-3">
        <input aria-label="Número de licitación" className={`${inputClass} max-w-xs`} placeholder="ID de la licitación"
          value={tenderId} onChange={(e) => setTenderId(e.target.value)} />
        <button type="submit" className={buttonClass} disabled={!tenderId}>Crear análisis</button>
      </form>
      {error && <p role="alert" className="text-red-700">{errorMessage(error)}</p>}
      {listError && <p role="alert" className="rounded border border-red-200 bg-red-50 p-3 text-sm text-red-800">{listError}</p>}
      <ul className="divide-y rounded bg-white shadow">
        {rows.map((a) => (
          <li key={a.id} className="flex items-center justify-between gap-3 p-4">
            <span>
              <Link to={`/app/analisis/${a.id}`} className="underline">Análisis {a.id} · licitación {a.tender}</Link>
              <span className="ml-2 text-sm text-slate-600">{a.status}</span>
            </span>
            <button type="button" disabled={remove.isPending}
              onClick={() => { setListError(''); setConfirmId(a.id) }}
              className="rounded border border-red-200 px-2 py-1 text-sm text-red-700 hover:bg-red-50">
              Eliminar
            </button>
          </li>
        ))}
      </ul>
      {confirmId !== null && (
        <ConfirmDelete
          title={`¿Eliminar el análisis ${confirmId}?`}
          detail="Se borrarán la matriz de cumplimiento, las tareas y el PPT de este análisis. Esta acción no se puede deshacer."
          pending={remove.isPending}
          onCancel={() => setConfirmId(null)}
          onConfirm={() => remove.mutate(confirmId)}
        />
      )}
    </section>
  )
}

type Submission = {
  provider: string; checklist: string[]; documents: { title: string; content: string }[];
  generated_at: string | null; ai_active: boolean; has_ppt: boolean
}

// Documentación para presentarse: la IA propone una lista y borradores editables.
function SubmissionSection({ analysisId }: { analysisId: string }) {
  const qc = useQueryClient()
  const key = ['analysis-submission', analysisId]
  const [error, setError] = useState('')
  const [status, setStatus] = useState('')
  const [draft, setDraft] = useState<{ checklist: string[]; documents: { title: string; content: string }[] } | null>(null)
  const { data } = useQuery({
    queryKey: key,
    queryFn: async () => {
      const res = (await api.get<Submission>(`/analyses/${analysisId}/submission/`)).data
      setDraft({ checklist: res.checklist, documents: res.documents })
      return res
    },
  })
  const generate = useMutation({
    mutationFn: async () => (await api.post<Submission>(`/analyses/${analysisId}/submission/generate/`)).data,
    onSuccess: (res) => {
      setDraft({ checklist: res.checklist, documents: res.documents })
      qc.setQueryData(key, res)
      setStatus(res.documents.length || res.checklist.length
        ? `Documentación generada (proveedor: ${res.provider}).`
        : 'La IA necesita el PPT para generar la documentación. Súbalo arriba.')
    },
    onError: (err) => setError(errorMessage(err)),
  })
  const save = useMutation({
    mutationFn: async () => (await api.patch<Submission>(`/analyses/${analysisId}/submission/`, draft)).data,
    onSuccess: (res) => { qc.setQueryData(key, res); setStatus('Cambios guardados.') },
    onError: (err) => setError(errorMessage(err)),
  })
  const downloadFile = async (ext: 'docx' | 'pdf') => {
    const res = await api.get(`/analyses/${analysisId}/submission/export.${ext}/`, { responseType: 'blob' })
    const link = document.createElement('a')
    link.href = URL.createObjectURL(res.data)
    link.download = `documentacion-presentarse-${analysisId}.${ext}`
    link.click()
    URL.revokeObjectURL(link.href)
  }
  if (!data || !draft) return null
  const updateDoc = (i: number, patch: Partial<{ title: string; content: string }>) =>
    setDraft({ ...draft, documents: draft.documents.map((d, k) => (k === i ? { ...d, ...patch } : d)) })
  return (
    <section className="space-y-3 rounded bg-white p-4 shadow">
      <h2 className="text-lg font-semibold">Documentación para presentarse</h2>
      <p className="text-sm text-slate-600">
        La IA le ayuda a preparar los documentos y la lista de comprobación para entrar en la licitación.
        Use su perfil y los documentos subidos en Mi empresa. Revise siempre el resultado.
      </p>
      <div className="flex flex-wrap items-center gap-2">
        <button className={buttonClass} onClick={() => { setError(''); setStatus(''); generate.mutate() }} disabled={generate.isPending}>
          {generate.isPending ? 'Generando…' : draft.documents.length ? 'Volver a generar' : 'Generar documentación con IA'}
        </button>
        {draft.documents.length > 0 && (
          <>
            <button className="rounded border px-3 py-1 text-sm" disabled={save.isPending} onClick={() => save.mutate()}>
              {save.isPending ? 'Guardando…' : 'Guardar cambios'}
            </button>
            <button className="rounded border px-3 py-1 text-sm" onClick={() => downloadFile('docx')}>Descargar Word</button>
            <button className="rounded border px-3 py-1 text-sm" onClick={() => downloadFile('pdf')}>Descargar PDF</button>
          </>
        )}
      </div>
      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      {status && <p role="status" className="text-sm text-slate-700">{status}</p>}
      {draft.checklist.length > 0 && (
        <div>
          <h3 className="font-medium">Lista de comprobación</h3>
          <ul className="list-disc pl-5 text-sm">
            {draft.checklist.map((c, i) => <li key={i}>{c}</li>)}
          </ul>
        </div>
      )}
      {draft.documents.map((d, i) => (
        <div key={i} className="space-y-1">
          <input aria-label={`Título del documento ${i + 1}`} className={`${inputClass} w-full font-medium`}
            value={d.title} onChange={(e) => updateDoc(i, { title: e.target.value })} />
          <textarea aria-label={`Texto de ${d.title}`} rows={5} className="w-full rounded border border-slate-300 p-2 text-sm"
            value={d.content} onChange={(e) => updateDoc(i, { content: e.target.value })} />
        </div>
      ))}
      {draft.checklist.length === 0 && draft.documents.length === 0 && (
        <p className="text-sm text-slate-500">Aún no hay documentación generada.</p>
      )}
    </section>
  )
}

// Matriz de cumplimiento y tareas de un análisis.
export function AnalysisDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const companyId = useSession((s) => s.companyId)
  const qc = useQueryClient()
  const [taskTitle, setTaskTitle] = useState('')
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [detailError, setDetailError] = useState('')
  const [pptFile, setPptFile] = useState<File | null>(null)
  const [pptMessage, setPptMessage] = useState('')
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
    queryFn: async () => (await api.get<Preview>(`/analyses/${id}/summary/`)).data,
  })
  const uploadPpt = useMutation({
    mutationFn: async (f: File) => {
      const body = new FormData()
      body.append('file', f)
      return (await api.post(`/analyses/${id}/ppt/`, body)).data
    },
    onSuccess: () => {
      setPptFile(null)
      setPptMessage('PPT guardado. Generando análisis…')
      qc.invalidateQueries({ queryKey: key })
      loadPreview()
    },
    onError: (err) => setPptMessage(errorMessage(err)),
  })
  const addTask = useMutation({
    mutationFn: (title: string) => api.post(`/analyses/${id}/tasks/`, { title }),
    onSuccess: () => { setTaskTitle(''); qc.invalidateQueries({ queryKey: key }) },
  })
  const remove = useMutation({
    mutationFn: () => api.delete(`/analyses/${id}/`),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['analyses', companyId] }); navigate('/app/analisis') },
    onError: (err) => { setConfirmDelete(false); setDetailError(errorMessage(err)) },
  })

  if (error) return <p role="alert" className="text-red-700">{errorMessage(error)}</p>
  if (!a) return <p>Cargando…</p>
  return (
    <article className="max-w-4xl space-y-6">
      <div className="flex items-center justify-between gap-3">
        <Link to="/app/analisis" className="text-sm underline">← Volver a análisis</Link>
        <button type="button" disabled={remove.isPending}
          onClick={() => { setDetailError(''); setConfirmDelete(true) }}
          className="rounded border border-red-200 px-2 py-1 text-sm text-red-700 hover:bg-red-50">
          Eliminar análisis
        </button>
      </div>
      {detailError && <p role="alert" className="rounded border border-red-200 bg-red-50 p-3 text-sm text-red-800">{detailError}</p>}
      {confirmDelete && (
        <ConfirmDelete
          title="¿Eliminar este análisis?"
          detail="Se borrarán la matriz de cumplimiento, las tareas y el PPT de este análisis. Esta acción no se puede deshacer."
          pending={remove.isPending}
          onCancel={() => setConfirmDelete(false)}
          onConfirm={() => remove.mutate()}
        />
      )}
      <h1 className="text-2xl font-semibold">Matriz de cumplimiento</h1>
      <p className="text-sm text-slate-600">Proveedor: {preview?.provider ?? a.provider}</p>
      <section className="space-y-2 rounded bg-white p-4 shadow">
        <h2 className="font-semibold">Vista previa del resumen (IA)</h2>
        {a.ai_active === false && (
          <p className="rounded border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
            La IA no está activa. Para analizar el PPT con IA, actívela en Mi empresa. Mientras tanto verá un resumen de demo.
          </p>
        )}
        {a.ai_active !== false && (
          <div className="rounded border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
            <p className="font-medium">PPT de referencia: {a.ppt_name || (a.has_ppt ? 'documento del pliego' : 'sin subir')}</p>
            <p className="mt-1 text-xs text-slate-600">
              {a.has_ppt
                ? 'Puede subir otro PPT para reemplazarlo.'
                : 'La IA necesita el PPT (pliego de prescripciones técnicas) para analizar. Súbalo en PDF, DOCX, TXT o MD.'}
            </p>
            <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-[1fr_auto]">
              <FileDrop
                file={pptFile}
                onChange={(f) => { setPptFile(f); setPptMessage('') }}
                accept=".md,.markdown,.txt,.pdf,.docx"
                label="Arrastra el PPT aquí o pulsa para elegirlo"
                hint="PDF, Word, texto o Markdown"
                ariaLabel="Archivo del PPT"
                disabled={uploadPpt.isPending}
                compact
              />
              <button type="button" className={`${buttonClass} self-center whitespace-nowrap`} disabled={!pptFile || uploadPpt.isPending}
                onClick={() => pptFile && uploadPpt.mutate(pptFile)}>
                {uploadPpt.isPending ? 'Subiendo…' : a.has_ppt ? 'Subir y volver a analizar' : 'Subir PPT y analizar'}
              </button>
            </div>
          </div>
        )}
        {pptMessage && <p role="status" className="text-xs text-slate-600">{pptMessage}</p>}
        <button className="rounded border px-3 py-1 text-sm" onClick={() => loadPreview()} disabled={previewLoading}>
          {previewLoading ? 'Generando…' : 'Generar vista previa'}
        </button>
        {preview?.needs_ppt && (
          <div className="rounded border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
            <p>{preview.message || 'La IA necesita el PPT para analizar. Súbalo en PDF, DOCX, TXT o MD.'}</p>
            <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-[1fr_auto]">
              <FileDrop
                file={pptFile}
                onChange={(f) => { setPptFile(f); setPptMessage('') }}
                accept=".md,.markdown,.txt,.pdf,.docx"
                label="Arrastra el PPT aquí o pulsa para elegirlo"
                hint="PDF, Word, texto o Markdown"
                ariaLabel="Archivo del PPT"
                disabled={uploadPpt.isPending}
                compact
              />
              <button type="button" className={`${buttonClass} self-center whitespace-nowrap`} disabled={!pptFile || uploadPpt.isPending}
                onClick={() => pptFile && uploadPpt.mutate(pptFile)}>
                {uploadPpt.isPending ? 'Subiendo…' : 'Subir PPT y analizar'}
              </button>
            </div>
          </div>
        )}
        {preview && preview.summary && <div className="text-sm"><p className="whitespace-pre-line">{preview.summary}</p>{preview.demo && <p className="mt-1 text-xs text-slate-500">Resumen de demo. Active su IA en Mi empresa o suba la información de su empresa para generar uno real.</p>}</div>}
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

      <SubmissionSection analysisId={id!} />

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
