import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useNavigate } from 'react-router-dom'
import { useState } from 'react'
import { api, errorMessage } from '../../lib/api'
import { useSession } from '../../lib/session'
import { Field, buttonClass, inputClass } from '../auth/AuthPages'

type Company = Record<string, unknown> & { id: number; onboarding_step: number; onboarding_completed: boolean }

// Campos de cada paso del asistente de inicio. Solo se envían estos campos.
const STEPS: { title: string; fields: { name: string; label: string }[] }[] = [
  { title: 'Datos básicos', fields: [
    { name: 'name', label: 'Nombre comercial' }, { name: 'tax_id', label: 'NIF / CIF' },
    { name: 'contact_email', label: 'Email de contacto' }, { name: 'phone', label: 'Teléfono' }] },
  { title: 'Actividad', fields: [
    { name: 'description', label: 'Descripción de la empresa' }, { name: 'sectors', label: 'Sectores (separados por comas)' }] },
  { title: 'Servicios y CPV', fields: [
    { name: 'services', label: 'Servicios (separados por comas)' }, { name: 'cpv_codes', label: 'Códigos CPV (separados por comas)' }] },
  { title: 'Territorio', fields: [
    { name: 'territories', label: 'Territorios (separados por comas)' }, { name: 'max_travel_km', label: 'Distancia máxima (km)' }] },
  { title: 'Capacidad', fields: [
    { name: 'budget_min', label: 'Presupuesto mínimo (€)' }, { name: 'budget_max', label: 'Presupuesto máximo (€)' },
    { name: 'employees', label: 'Número de empleados' }] },
  { title: 'Preferencias', fields: [
    { name: 'preferred_contract_types', label: 'Tipos de contrato (separados por comas)' },
    { name: 'alert_frequency', label: 'Frecuencia de alertas (daily, weekly)' }] },
  { title: 'Certificaciones', fields: [
    { name: 'certifications', label: 'Certificaciones (separadas por comas)' }] },
]

// Convierte texto "a, b" en lista. Los números se dejan como texto para el backend.
function toPayload(values: Record<string, string>) {
  const out: Record<string, unknown> = {}
  for (const [k, v] of Object.entries(values)) {
    if (v === '' || v === undefined) continue
    out[k] = ['sectors', 'services', 'cpv_codes', 'territories', 'preferred_contract_types', 'certifications'].includes(k)
      ? v.split(',').map((s) => s.trim()).filter(Boolean)
      : v
  }
  return out
}

export function OnboardingPage() {
  const navigate = useNavigate()
  const qc = useQueryClient()
  const companyId = useSession((s) => s.companyId)
  const [error, setError] = useState('')
  const { data: company } = useQuery({
    queryKey: ['company', companyId],
    enabled: companyId !== null,
    queryFn: async () => (await api.get<Company>(`/companies/${companyId}/`)).data,
  })
  const step = Math.min(Math.max(company?.onboarding_step ?? 1, 1), STEPS.length)
  const current = STEPS[step - 1]

  const schema = z.object(Object.fromEntries(current.fields.map((f) => [f.name, z.string()])))
  const { register, handleSubmit, formState: { isSubmitting } } = useForm({
    resolver: zodResolver(schema),
    values: Object.fromEntries(current.fields.map((f) => [f.name, String(company?.[f.name] ?? '')])),
  })

  const save = useMutation({
    mutationFn: async (values: Record<string, string>) => {
      const { data } = await api.patch(`/companies/${companyId}/onboarding/step/${step}/`, toPayload(values))
      if (step === STEPS.length) await api.post(`/companies/${companyId}/onboarding/`)
      return data
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['company', companyId] })
      if (step === STEPS.length) navigate('/app/licitaciones')
    },
    onError: (err) => setError(errorMessage(err)),
  })

  if (companyId === null) {
    return <p>Cree o seleccione una empresa para empezar.</p>
  }
  if (!company) return <p>Cargando…</p>

  return (
    <section className="max-w-xl">
      <h1 className="mb-2 text-2xl font-semibold">Configurar la empresa</h1>
      <p className="mb-4 text-sm text-slate-600">Paso {step} de {STEPS.length}: {current.title}</p>
      <form onSubmit={handleSubmit((v) => save.mutate(v as Record<string, string>))} className="space-y-4" noValidate>
        {current.fields.map((f) => (
          <Field key={f.name} label={f.label} id={f.name}>
            <input id={f.name} className={inputClass} {...register(f.name)} />
          </Field>
        ))}
        {error && <p role="alert" className="text-red-700">{error}</p>}
        <button type="submit" disabled={isSubmitting || save.isPending} className={buttonClass}>
          {step === STEPS.length ? 'Terminar' : 'Siguiente'}
        </button>
      </form>
    </section>
  )
}

export function CompanyProfilePage() {
  const qc = useQueryClient()
  const companyId = useSession((s) => s.companyId)
  const [message, setMessage] = useState('')
  const { data: company } = useQuery({
    queryKey: ['company', companyId],
    enabled: companyId !== null,
    queryFn: async () => (await api.get<Company>(`/companies/${companyId}/`)).data,
  })
  const { data: completeness } = useQuery({
    queryKey: ['completeness', companyId],
    enabled: companyId !== null,
    queryFn: async () => (await api.get(`/companies/${companyId}/profile-completeness/`)).data,
  })
  const schema = z.object({ name: z.string().min(2, 'Escriba el nombre'), contact_email: z.string().email('Email no válido') })
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm({
    resolver: zodResolver(schema),
    values: { name: String(company?.name ?? ''), contact_email: String(company?.contact_email ?? '') },
  })

  const update = useMutation({
    mutationFn: (values: Record<string, string>) => api.patch(`/companies/${companyId}/`, values),
    onSuccess: () => {
      setMessage('Datos guardados.')
      qc.invalidateQueries({ queryKey: ['company', companyId] })
      qc.invalidateQueries({ queryKey: ['completeness', companyId] })
    },
    onError: (err) => setMessage(errorMessage(err)),
  })

  if (companyId === null) return <p>Seleccione una empresa.</p>
  if (!company) return <p>Cargando…</p>

  return (
    <section className="max-w-xl space-y-6">
      <h1 className="text-2xl font-semibold">Perfil de empresa</h1>
      {completeness && (
        <div>
          <p className="mb-2 font-medium">Completado: {completeness.percent}%</p>
          <ul className="space-y-1 text-sm">
            {completeness.items.map((i: { label: string; done: boolean }) => (
              <li key={i.label}>{i.done ? '✔' : '✘'} {i.label}</li>
            ))}
          </ul>
        </div>
      )}
      <form onSubmit={handleSubmit((v) => update.mutate(v as Record<string, string>))} className="space-y-4" noValidate>
        <Field label="Nombre comercial" id="name" error={errors.name?.message as string}>
          <input id="name" className={inputClass} {...register('name')} />
        </Field>
        <Field label="Email de contacto" id="contact_email" error={errors.contact_email?.message as string}>
          <input id="contact_email" className={inputClass} {...register('contact_email')} />
        </Field>
        {message && <p role="status" className="text-sm">{message}</p>}
        <button type="submit" disabled={isSubmitting} className={buttonClass}>Guardar</button>
      </form>
    </section>
  )
}
