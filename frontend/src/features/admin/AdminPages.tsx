import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, errorMessage } from '../../lib/api'
import { buttonClass } from '../auth/AuthPages'

type Run = {
  id: number; source: string; status: string; started_at: string
  created_count: number; updated_count: number; unchanged_count: number; error_count?: number
}

// Panel de ingestión. Solo el superadministrador puede usarlo (el backend lo comprueba).
export function IngestionPage() {
  const qc = useQueryClient()
  const [file, setFile] = useState<File | null>(null)
  const [message, setMessage] = useState('')

  const { data, error } = useQuery({
    queryKey: ['ingestion-runs'],
    queryFn: async () => (await api.get<{ results?: Run[] } | Run[]>('/admin/ingestion/runs/')).data,
  })
  const runs = Array.isArray(data) ? data : data?.results ?? []

  const upload = useMutation({
    mutationFn: async (f: File) => {
      const body = new FormData()
      body.append('file', f)
      return (await api.post('/admin/tenders/import/', body)).data
    },
    onSuccess: () => {
      setMessage('Importación en cola. Actualice el historial en unos segundos.')
      setFile(null)
      qc.invalidateQueries({ queryKey: ['ingestion-runs'] })
    },
    onError: (err) => setMessage(errorMessage(err)),
  })

  if (error) return <p role="alert" className="text-red-700">{errorMessage(error)}</p>
  return (
    <section className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold">Importar licitaciones</h1>
      <form onSubmit={(e) => { e.preventDefault(); if (file) upload.mutate(file) }} className="flex flex-wrap items-center gap-3">
        <input type="file" accept=".csv,.json" aria-label="Archivo CSV o JSON"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        <button type="submit" disabled={!file || upload.isPending} className={buttonClass}>Importar</button>
      </form>
      {message && <p role="status">{message}</p>}

      <h2 className="text-lg font-semibold">Historial</h2>
      <table className="w-full bg-white text-sm shadow">
        <thead className="text-left">
          <tr><th className="p-2">Fecha</th><th>Origen</th><th>Estado</th><th>Nuevas</th><th>Actualizadas</th><th>Sin cambios</th></tr>
        </thead>
        <tbody>
          {runs.map((r) => (
            <tr key={r.id} className="border-t">
              <td className="p-2">{new Date(r.started_at).toLocaleString('es-ES')}</td>
              <td>{r.source}</td><td>{r.status}</td>
              <td>{r.created_count}</td><td>{r.updated_count}</td><td>{r.unchanged_count}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {runs.length === 0 && <p>Todavía no hay importaciones.</p>}
    </section>
  )
}
