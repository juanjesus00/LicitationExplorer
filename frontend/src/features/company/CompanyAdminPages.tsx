import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, errorMessage } from '../../lib/api'
import { useSession } from '../../lib/session'
import { buttonClass, inputClass } from '../auth/AuthPages'
import { FileDrop } from '../../components/FileDrop'

type Doc = {
  id: number; name: string; doc_type: string; extraction_status: string; version: number;
  ai_usage_allowed: boolean; ai_review?: { valid?: boolean; reason?: string; useful_for?: string[]; provider?: string } | null;
  ai_reviewed_at?: string | null;
}
const DOC_TYPES = [
  { value: 'corporate', label: 'Presentación corporativa' },
  { value: 'catalog', label: 'Catálogo' },
  { value: 'datasheet', label: 'Ficha técnica' },
  { value: 'certificate', label: 'Certificación' },
  { value: 'cv', label: 'CV del equipo' },
  { value: 'org_chart', label: 'Organigrama' },
  { value: 'machinery', label: 'Maquinaria' },
  { value: 'quality', label: 'Calidad/seguridad/medio ambiente' },
  { value: 'reference', label: 'Experiencia y referencias' },
  { value: 'previous_memory', label: 'Memoria técnica anterior' },
  { value: 'template', label: 'Plantilla corporativa' },
  { value: 'logo', label: 'Logotipo' },
]
type Member = { id: number; role: string; status: string; user: { email: string } | number; email?: string }

const ROLES = [
  { value: 'company_admin', label: 'Administrador' },
  { value: 'commercial', label: 'Comercial' },
  { value: 'technical', label: 'Técnico' },
  { value: 'read_only', label: 'Solo lectura' },
]

// Documentos de la empresa (base de conocimiento). Subida y borrado.
export function CompanyDocumentsPage() {
  const companyId = useSession((s) => s.companyId)
  const qc = useQueryClient()
  const [name, setName] = useState('')
  const [docType, setDocType] = useState('corporate')
  const [file, setFile] = useState<File | null>(null)
  const [uploaded, setUploaded] = useState('')
  const key = ['company-docs', companyId]
  const { data, error } = useQuery({
    queryKey: key,
    enabled: companyId !== null,
    queryFn: async () => (await api.get<{ results?: Doc[] } | Doc[]>(`/companies/${companyId}/documents/`)).data,
  })
  const docs = Array.isArray(data) ? data : data?.results ?? []

  const upload = useMutation({
    mutationFn: async () => {
      const body = new FormData()
      body.append('name', name || file?.name || 'Documento')
      body.append('file', file!)
      body.append('doc_type', docType)
      return (await api.post(`/companies/${companyId}/documents/`, body)).data
    },
    onSuccess: () => {
      setUploaded(name || file?.name || 'Documento')
      setName(''); setFile(null)
      qc.invalidateQueries({ queryKey: key })
    },
  })
  const remove = useMutation({
    mutationFn: (id: number) => api.delete(`/companies/${companyId}/documents/${id}/`),
    onSuccess: () => qc.invalidateQueries({ queryKey: key }),
  })
  const review = useMutation({
    mutationFn: (id: number) => api.post(`/companies/${companyId}/documents/${id}/review/`),
    onSuccess: () => qc.invalidateQueries({ queryKey: key }),
  })

  if (companyId === null) return <p>Seleccione una empresa.</p>
  if (error) return <p role="alert" className="text-red-700">{errorMessage(error)}</p>
  return (
    <section className="mx-auto max-w-4xl space-y-8">
      <header>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">Documentos de la empresa</h1>
        <p className="mt-1 max-w-2xl text-sm text-slate-500">
          Suba aquí sus certificados, fichas técnicas, memorias anteriores y otros documentos.
          La IA revisa cada uno al subirlo y lo usa como contexto en el análisis de licitaciones.
        </p>
      </header>

      <form onSubmit={(e) => { e.preventDefault(); if (file) { setUploaded(''); upload.mutate() } }}
        className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-semibold text-slate-900">Subir un documento</h2>
        <p className="mt-1 text-sm text-slate-500">Pulse la zona o arrastre el archivo. Después indique el nombre y el tipo.</p>
        <FileDrop
          file={file}
          onChange={(f) => { setFile(f); if (upload.error) upload.reset() }}
          accept=".md,.markdown,.txt,.pdf,.docx,.xlsx,.png,.jpg,.jpeg"
          label="Arrastra el archivo aquí o pulsa para elegirlo"
          hint="PDF, Word, Excel, texto o imagen · máximo 25 MB"
          ariaLabel="Archivo del documento"
          disabled={upload.isPending}
          className="mt-4"
        />
        <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-[1fr_1fr_auto]">
          <label className="block text-sm">
            <span className="mb-1 block font-medium text-slate-700">Nombre (opcional)</span>
            <input aria-label="Nombre del documento" className={inputClass} value={name}
              onChange={(e) => setName(e.target.value)} placeholder="Ej.: Certificado ISO 9001" />
          </label>
          <label className="block text-sm">
            <span className="mb-1 block font-medium text-slate-700">Tipo de documento</span>
            <select aria-label="Tipo de documento" className={inputClass} value={docType} onChange={(e) => setDocType(e.target.value)}>
              {DOC_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
            </select>
          </label>
          <div className="flex items-end">
            <button type="submit" className={`${buttonClass} w-full sm:w-auto`} disabled={!file || upload.isPending}>
              {upload.isPending ? 'Subiendo y revisando…' : 'Subir documento'}
            </button>
          </div>
        </div>
        {upload.error && (
          <p role="alert" className="mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
            {errorMessage(upload.error)}
          </p>
        )}
        {uploaded && !upload.error && (
          <p role="status" className="mt-3 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-900">
            «{uploaded}» subido. La IA ya lo ha revisado.
          </p>
        )}
      </form>

      <section className="space-y-4">
        <div className="flex items-baseline justify-between gap-3">
          <h2 className="text-lg font-semibold text-slate-900">Documentos guardados</h2>
          <span className="text-sm text-slate-500">{docs.length} {docs.length === 1 ? 'documento' : 'documentos'}</span>
        </div>
        {docs.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-300 bg-white/60 px-6 py-10 text-center">
            <p className="font-medium text-slate-700">Todavía no hay documentos</p>
            <p className="mt-1 text-sm text-slate-500">Suba el primero arriba para que la IA pueda usar su información.</p>
          </div>
        ) : (
          <ul className="space-y-3">
            {docs.map((d) => {
              const reviewDone = d.ai_review && typeof d.ai_review.valid === 'boolean'
              const valid = Boolean(d.ai_review?.valid)
              const typeLabel = DOC_TYPES.find((t) => t.value === d.doc_type)?.label ?? d.doc_type
              return (
                <li key={d.id} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="truncate font-semibold text-slate-900" title={d.name}>{d.name}</h3>
                        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600">v{d.version}</span>
                        {d.extraction_status === 'done' && (
                          <span className="rounded-full bg-sky-50 px-2 py-0.5 text-xs font-medium text-sky-700">Texto leído</span>
                        )}
                        {d.extraction_status === 'error' && (
                          <span className="rounded-full bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-700">No se pudo leer</span>
                        )}
                        {d.extraction_status === 'pending' && (
                          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-500">Sin texto</span>
                        )}
                      </div>
                      <p className="mt-1 text-sm text-slate-500">{typeLabel}</p>
                      <div className={`mt-3 rounded-lg border px-3 py-2 text-sm ${reviewDone ? (valid ? 'border-emerald-200 bg-emerald-50 text-emerald-900' : 'border-red-200 bg-red-50 text-red-900') : 'border-slate-200 bg-slate-50 text-slate-500'}`}>
                        <p className="flex items-center gap-2 font-medium">
                          <span className={`inline-block h-2 w-2 rounded-full ${reviewDone ? (valid ? 'bg-emerald-500' : 'bg-red-500') : 'bg-slate-400'}`} />
                          {reviewDone ? (valid ? 'Válido según la IA' : 'No válido según la IA') : 'Sin revisar con IA'}
                        </p>
                        {reviewDone && d.ai_review?.reason && <p className="mt-1 text-xs opacity-90">{d.ai_review.reason}</p>}
                        {reviewDone && d.ai_review?.useful_for && d.ai_review.useful_for.length > 0 && (
                          <p className="mt-1 text-xs opacity-90">Sirve para: {d.ai_review.useful_for.join(', ')}</p>
                        )}
                      </div>
                    </div>
                    <div className="flex shrink-0 flex-col items-stretch gap-2 sm:items-end">
                      <button type="button" disabled={review.isPending || d.extraction_status !== 'done'}
                        onClick={() => review.mutate(d.id)}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50">
                        {review.isPending ? 'Revisando…' : 'Revisar con IA'}
                      </button>
                      <button type="button" onClick={() => remove.mutate(d.id)}
                        className="rounded-lg px-3 py-1.5 text-sm font-medium text-red-700 hover:bg-red-50">
                        Borrar
                      </button>
                    </div>
                  </div>
                </li>
              )
            })}
          </ul>
        )}
      </section>
    </section>
  )
}

// Miembros de la empresa e invitaciones.
export function CompanyMembersPage() {
  const companyId = useSession((s) => s.companyId)
  const qc = useQueryClient()
  const [email, setEmail] = useState('')
  const [role, setRole] = useState('commercial')
  const key = ['company-members', companyId]
  const { data, error } = useQuery({
    queryKey: key,
    enabled: companyId !== null,
    queryFn: async () => (await api.get<{ results?: Member[] } | Member[]>(`/companies/${companyId}/members/`)).data,
  })
  const members = Array.isArray(data) ? data : data?.results ?? []

  const invite = useMutation({
    mutationFn: async () => (await api.post(`/companies/${companyId}/members/`, { email, role })).data,
    onSuccess: () => { setEmail(''); qc.invalidateQueries({ queryKey: key }) },
  })

  if (companyId === null) return <p>Seleccione una empresa.</p>
  if (error) return <p role="alert" className="text-red-700">{errorMessage(error)}</p>
  return (
    <section className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold">Usuarios de la empresa</h1>
      <form onSubmit={(e) => { e.preventDefault(); if (email) invite.mutate() }} className="flex flex-wrap gap-3">
        <input type="email" aria-label="Correo a invitar" className={`${inputClass} max-w-xs`} value={email}
          onChange={(e) => setEmail(e.target.value)} placeholder="correo@empresa.es" />
        <select aria-label="Rol" className={inputClass} value={role} onChange={(e) => setRole(e.target.value)}>
          {ROLES.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
        </select>
        <button type="submit" className={buttonClass} disabled={!email || invite.isPending}>Invitar</button>
      </form>
      {invite.error && <p role="alert" className="text-red-700">{errorMessage(invite.error)}</p>}
      <table className="w-full bg-white text-sm shadow">
        <thead className="text-left"><tr><th className="p-2">Usuario</th><th>Rol</th><th>Estado</th></tr></thead>
        <tbody>
          {members.map((m) => (
            <tr key={m.id} className="border-t">
              <td className="p-2">{m.email ?? (typeof m.user === 'object' ? m.user.email : m.user)}</td>
              <td>{m.role}</td><td>{m.status}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}
