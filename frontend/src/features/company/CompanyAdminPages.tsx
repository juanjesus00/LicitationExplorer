import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, errorMessage } from '../../lib/api'
import { useSession } from '../../lib/session'
import { buttonClass, inputClass } from '../auth/AuthPages'

type Doc = { id: number; name: string; doc_type: string; extraction_status: string; version: number; ai_usage_allowed: boolean }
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
  const [file, setFile] = useState<File | null>(null)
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
      body.append('doc_type', 'corporate')
      return (await api.post(`/companies/${companyId}/documents/`, body)).data
    },
    onSuccess: () => { setName(''); setFile(null); qc.invalidateQueries({ queryKey: key }) },
  })
  const remove = useMutation({
    mutationFn: (id: number) => api.delete(`/companies/${companyId}/documents/${id}/`),
    onSuccess: () => qc.invalidateQueries({ queryKey: key }),
  })

  if (companyId === null) return <p>Seleccione una empresa.</p>
  if (error) return <p role="alert" className="text-red-700">{errorMessage(error)}</p>
  return (
    <section className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold">Documentos de la empresa</h1>
      <form onSubmit={(e) => { e.preventDefault(); if (file) upload.mutate() }} className="flex flex-wrap gap-3">
        <input aria-label="Nombre del documento" className={`${inputClass} max-w-xs`} value={name}
          onChange={(e) => setName(e.target.value)} placeholder="Nombre (opcional)" />
        <input type="file" accept=".md,.markdown,.txt,.pdf,.docx,.xlsx,.png,.jpg,.jpeg" aria-label="Archivo del documento" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        <button type="submit" className={buttonClass} disabled={!file || upload.isPending}>Subir</button>
      </form>
      {upload.error && <p role="alert" className="text-red-700">{errorMessage(upload.error)}</p>}
      <table className="w-full bg-white text-sm shadow">
        <thead className="text-left"><tr><th className="p-2">Nombre</th><th>Tipo</th><th>Versión</th><th>Estado</th><th></th></tr></thead>
        <tbody>
          {docs.map((d) => (
            <tr key={d.id} className="border-t">
              <td className="p-2">{d.name}</td><td>{d.doc_type}</td><td>{d.version}</td><td>{d.extraction_status}</td>
              <td><button className="text-red-700 underline" onClick={() => remove.mutate(d.id)}>Borrar</button></td>
            </tr>
          ))}
        </tbody>
      </table>
      {docs.length === 0 && <p>No hay documentos todavía.</p>}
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
