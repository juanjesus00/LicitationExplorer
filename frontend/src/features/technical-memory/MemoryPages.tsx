import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { api, errorMessage } from '../../lib/api'
import { buttonClass } from '../auth/AuthPages'
import { FileDrop } from '../../components/FileDrop'

type Section = { id: number; title: string; content: string; unverified_claims: string[] }
type Memory = { id: number; sections: Section[] }

// Descarga un archivo de la API con el token. Un enlace directo no envía el token.
async function download(url: string, filename: string) {
  const res = await api.get(url, { responseType: 'blob' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(res.data)
  link.download = filename
  link.click()
  URL.revokeObjectURL(link.href)
}

// Memoria técnica de un análisis: una sección por criterio. Las frases sin verificar se marcan.
export function MemoryPage() {
  const { analysisId } = useParams()
  const qc = useQueryClient()
  const { data: memory, error } = useQuery({
    queryKey: ['memory', analysisId],
    queryFn: async () => (await api.get<Memory>(`/analyses/${analysisId}/memory/`)).data,
  })
  const [exportError, setExportError] = useState('')
  const [aiMessage, setAiMessage] = useState('')
  const generate = useMutation({
    mutationFn: async () => (await api.post<{ provider: string; generated: number }>(`/analyses/${analysisId}/memory/generate/`)).data,
    onSuccess: (res) => {
      setAiMessage(`Memoria redactada (${res.generated} secciones, proveedor: ${res.provider}).`)
      qc.invalidateQueries({ queryKey: ['memory', analysisId] })
    },
    onError: (err) => setAiMessage(errorMessage(err)),
  })
  if (error) return <p role="alert" className="text-red-700">{errorMessage(error)}</p>
  if (!memory) return <p>Cargando…</p>
  const exportFile = (ext: 'pdf' | 'docx') => {
    setExportError('')
    download(`/analyses/${analysisId}/memory/export.${ext}`, `memoria-tecnica-${analysisId}.${ext}`)
      .catch((err) => setExportError(errorMessage(err)))
  }
  return (
    <article className="max-w-3xl space-y-6">
      <Link to={`/app/analisis/${analysisId}`} className="text-sm underline">← Volver al análisis</Link>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">Memoria técnica</h1>
        <div className="flex gap-2">
          <button className={buttonClass} onClick={() => exportFile('docx')}>Descargar Word</button>
          <button className={buttonClass} onClick={() => exportFile('pdf')}>Descargar PDF</button>
        </div>
      </div>
      {exportError && <p role="alert" className="text-sm text-red-700">{exportError}</p>}
      <div className="flex flex-wrap items-center gap-3">
        <button className={buttonClass} onClick={() => generate.mutate()} disabled={generate.isPending}>
          {generate.isPending ? 'Redactando…' : 'Redactar con IA'}
        </button>
        {aiMessage && <p role="status" className="text-sm text-slate-700">{aiMessage}</p>}
      </div>
      <p className="text-sm text-slate-600">La IA usa la información de su empresa. Revise siempre el texto antes de presentarlo.</p>
      {memory.sections.map((s) => (
        <SectionEditor key={s.id} analysisId={analysisId!} section={s} />
      ))}
      {memory.sections.length === 0 && <p>Esta memoria no tiene secciones.</p>}
    </article>
  )
}

function SectionEditor({ analysisId, section }: { analysisId: string; section: Section }) {
  const qc = useQueryClient()
  const [text, setText] = useState(section.content)
  const [showVersions, setShowVersions] = useState(false)
  useEffect(() => setText(section.content), [section.content])

  const save = useMutation({
    mutationFn: () => api.patch(`/analyses/${analysisId}/memory/sections/${section.id}/`, { content: text }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['memory', analysisId] }),
  })
  const importFile = useMutation({
    mutationFn: (file: File) => {
      const form = new FormData()
      form.append('file', file)
      return api.post(`/analyses/${analysisId}/memory/sections/${section.id}/import/`, form)
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['memory', analysisId] }),
  })
  const { data: versions = [] } = useQuery({
    queryKey: ['versions', section.id],
    enabled: showVersions,
    queryFn: async () => (await api.get<{ id: number; content: string; created_at: string }[]>(
      `/analyses/${analysisId}/memory/sections/${section.id}/versions/`)).data,
  })

  return (
    <section className="space-y-2 rounded bg-white p-4 shadow">
      <h2 className="font-semibold">{section.title}</h2>
      <textarea aria-label={`Texto de ${section.title}`} rows={6} className="w-full rounded border border-slate-300 p-2"
        value={text} onChange={(e) => setText(e.target.value)} />
      {section.unverified_claims.length > 0 && (
        <p className="rounded bg-amber-100 p-2 text-sm">
          Frases sin verificar en sus documentos: {section.unverified_claims.join(' · ')}
        </p>
      )}
      <div className="flex flex-wrap items-start gap-3">
        <button className={buttonClass} onClick={() => save.mutate()} disabled={save.isPending || text === section.content}>
          Guardar
        </button>
        <button className="self-center text-sm underline" onClick={() => setShowVersions((v) => !v)}>Versiones</button>
      </div>
      <FileDrop
        file={null}
        onChange={(f) => { if (f) importFile.mutate(f) }}
        accept=".md,.txt"
        label="Importar .md o .txt en esta sección"
        hint="Arrastra el archivo o pulsa para elegirlo"
        ariaLabel="Importar sección desde archivo"
        disabled={importFile.isPending}
        compact
        className="max-w-md"
      />
      {importFile.error && <p role="alert" className="text-sm text-red-700">{errorMessage(importFile.error)}</p>}
      {showVersions && (
        <ul className="space-y-1 text-sm">
          {versions.map((v) => (
            <li key={v.id}>{new Date(v.created_at).toLocaleString('es-ES')}: {v.content.slice(0, 80)}</li>
          ))}
          {versions.length === 0 && <li>Sin versiones anteriores.</li>}
        </ul>
      )}
    </section>
  )
}
