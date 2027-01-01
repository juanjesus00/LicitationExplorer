import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { api, errorMessage } from '../../lib/api'
import { useSession } from '../../lib/session'
import { buttonClass, inputClass } from '../auth/AuthPages'

type Company = { id: number; name: string; account_type?: 'company' | 'individual' }

// Elige la empresa activa. Si el usuario no tiene ninguna, deja crear una.
export function CompanySwitcher() {
  const companyId = useSession((s) => s.companyId)
  const accountType = useSession((s) => s.accountType)
  const setCompany = useSession((s) => s.setCompany)
  const setAccountType = useSession((s) => s.setAccountType)
  const qc = useQueryClient()
  const [name, setName] = useState('')

  const { data, error, isLoading } = useQuery({
    queryKey: ['companies'],
    queryFn: async () => {
      const res = await api.get<{ results?: Company[] } | Company[]>('/companies/')
      return Array.isArray(res.data) ? res.data : res.data.results ?? []
    },
  })
  const companies = data ?? []

  // Si la empresa guardada ya no existe, o no hay ninguna elegida, usa la primera.
  useEffect(() => {
    if (companies.length === 0) return
    const active = companies.find((c) => c.id === companyId) ?? companies[0]
    if (companyId === null || active.id !== companyId) setCompany(active.id, active.account_type ?? 'company')
    else if (accountType === null) setAccountType(active.account_type ?? 'company')
  }, [companies, companyId, accountType, setCompany, setAccountType])

  const create = useMutation({
    mutationFn: async (n: string) => (await api.post<Company>('/companies/', { name: n })).data,
    onSuccess: (c) => {
      setName('')
      setCompany(c.id, c.account_type ?? 'company')
      qc.invalidateQueries({ queryKey: ['companies'] })
    },
  })

  if (isLoading) return <p>Cargando empresas…</p>
  if (error) return <p role="alert" className="text-red-700">{errorMessage(error)}</p>

  if (companies.length === 0) {
    return (
      <section className="max-w-md space-y-4">
        <h1 className="text-2xl font-semibold">Cree su empresa</h1>
        <p className="text-sm text-slate-600">Necesita una empresa para usar el panel.</p>
        <form onSubmit={(e) => { e.preventDefault(); if (name.trim()) create.mutate(name.trim()) }} className="flex gap-3">
          <input aria-label="Nombre de la empresa" className={inputClass} value={name}
            onChange={(e) => setName(e.target.value)} placeholder="Nombre comercial" />
          <button type="submit" className={buttonClass} disabled={!name.trim() || create.isPending}>Crear</button>
        </form>
        {create.error && <p role="alert" className="text-red-700">{errorMessage(create.error)}</p>}
      </section>
    )
  }

  return (
    <select aria-label="Empresa activa" className="rounded px-2 py-1 text-slate-900" value={companyId ?? ''}
      onChange={(e) => {
        const id = Number(e.target.value)
        const picked = companies.find((c) => c.id === id)
        setCompany(id, picked?.account_type ?? 'company')
      }}>
      {companies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
    </select>
  )
}
