import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useNavigate } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { api, errorMessage } from '../../lib/api'
import { useSession } from '../../lib/session'
import { Field, buttonClass, inputClass } from '../auth/AuthPages'
import { FileDrop } from '../../components/FileDrop'

type Company = Record<string, unknown> & { id: number; onboarding_step: number; onboarding_completed: boolean }

// Campos de cada paso del asistente de inicio. Solo se envían estos campos.
type StepField = { name: string; label: string; hint?: string }

// Cada paso explica para qué sirve. Así el usuario sabe por qué se piden los datos.
const STEPS: { title: string; why: string; fields: StepField[] }[] = [
  { title: 'Datos básicos', why: 'Estos datos identifican a tu empresa en el portal y en tus documentos.', fields: [
    { name: 'name', label: 'Nombre comercial' }, { name: 'tax_id', label: 'NIF / CIF' },
    { name: 'contact_email', label: 'Email de contacto' }, { name: 'phone', label: 'Teléfono' }] },
  { title: 'Actividad', why: 'Describe qué hace tu empresa. El radar usa esta información para encontrar licitaciones afines.', fields: [
    { name: 'description', label: 'Descripción de la empresa' },
    { name: 'sectors', label: 'Sectores (separados por comas)', hint: 'Ejemplo: limpieza, informática, obras' }] },
  { title: 'Servicios y CPV', why: 'Los códigos CPV son la clasificación oficial de los contratos. Cuantos más coincidan, mejor encaje.', fields: [
    { name: 'services', label: 'Servicios (separados por comas)' },
    { name: 'cpv_codes', label: 'Códigos CPV (separados por comas)', hint: 'Ejemplo: 45000000-7, 72000000-5' }] },
  { title: 'Territorio', why: 'Indica dónde puedes trabajar. Las licitaciones de tu zona suben en el ranking.', fields: [
    { name: 'territories', label: 'Territorios (separados por comas)', hint: 'Ejemplo: Canarias, Las Palmas' },
    { name: 'max_travel_km', label: 'Distancia máxima (km)' }] },
  { title: 'Capacidad', why: 'El importe de los contratos que puedes asumir. Así se evitan licitaciones demasiado grandes o pequeñas.', fields: [
    { name: 'budget_min', label: 'Presupuesto mínimo (€)' }, { name: 'budget_max', label: 'Presupuesto máximo (€)' },
    { name: 'employees', label: 'Número de empleados' }] },
  { title: 'Preferencias', why: 'Tus preferencias de contrato y de avisos. Puedes cambiarlas más adelante.', fields: [
    { name: 'preferred_contract_types', label: 'Tipos de contrato (separados por comas)', hint: 'Ejemplo: servicios, suministros' },
    { name: 'alert_frequency', label: 'Frecuencia de alertas (daily, weekly)', hint: 'Escriba daily (diaria) o weekly (semanal)' }] },
  { title: 'Certificaciones', why: 'Las certificaciones suelen ser requisito en los pliegos. Indicarlas evita falsos encajes.', fields: [
    { name: 'certifications', label: 'Certificaciones (separadas por comas)', hint: 'Ejemplo: ISO 9001, ISO 14001' }] },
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

  const percent = Math.round(((step - 1) / STEPS.length) * 100)

  return (
    <section className="max-w-xl">
      <h1 className="mb-2 text-2xl font-semibold">Configurar la empresa</h1>

      <div className="mb-6" aria-label={`Progreso: paso ${step} de ${STEPS.length}`}>
        <div className="mb-2 flex justify-between text-xs text-slate-500">
          {STEPS.map((s, i) => (
            <span key={s.title} className={`flex flex-col items-center gap-1 ${i + 1 <= step ? 'text-emerald-800' : ''}`}>
              <span className={`flex h-6 w-6 items-center justify-center rounded-full text-xs font-semibold transition-all duration-500 ${
                i + 1 < step ? 'bg-emerald-700 text-white' : i + 1 === step ? 'scale-110 bg-emerald-800 text-white ring-4 ring-emerald-200' : 'bg-slate-200 text-slate-600'
              }`}>
                {i + 1 < step ? '✔' : i + 1}
              </span>
            </span>
          ))}
        </div>
        <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
          <div className="h-full rounded-full bg-emerald-700 transition-all duration-700 ease-out" style={{ width: `${percent}%` }} />
        </div>
      </div>

      <div key={step} className="mb-4 animate-[fadeIn_400ms_ease-out] rounded-md border border-emerald-200 bg-emerald-50 p-4">
        <p className="text-sm font-semibold text-emerald-900">Paso {step} de {STEPS.length}: {current.title}</p>
        <p className="mt-1 text-sm text-emerald-900/80">{current.why}</p>
      </div>

      <form onSubmit={handleSubmit((v) => save.mutate(v as Record<string, string>))} className="space-y-4" noValidate>
        {current.fields.map((f) => (
          <Field key={f.name} label={f.label} id={f.name}>
            <input id={f.name} className={inputClass} {...register(f.name)} />
            {f.hint && <p className="mt-1 text-xs text-slate-500">{f.hint}</p>}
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

// Campos del perfil que se editan en la página, agrupados por bloque.
const PROFILE_GROUPS: { title: string; fields: StepField[] }[] = [
  { title: 'Datos básicos', fields: [
    { name: 'name', label: 'Nombre comercial' }, { name: 'legal_name', label: 'Razón social' },
    { name: 'tax_id', label: 'NIF / CIF' }, { name: 'website', label: 'Web' },
    { name: 'contact_email', label: 'Email de contacto' }, { name: 'phone', label: 'Teléfono' },
    { name: 'address', label: 'Dirección' }, { name: 'community', label: 'Comunidad autónoma' },
    { name: 'province', label: 'Provincia' }, { name: 'island', label: 'Isla' },
    { name: 'municipality', label: 'Municipio' }, { name: 'founded_year', label: 'Año de constitución' },
    { name: 'employees', label: 'Número de empleados' }, { name: 'annual_revenue_range', label: 'Facturación anual (rango)' },
    { name: 'description', label: 'Descripción' }] },
  { title: 'Actividad y CPV', fields: [
    { name: 'sectors', label: 'Sectores', hint: 'Separados por comas' }, { name: 'services', label: 'Servicios', hint: 'Separados por comas' },
    { name: 'products', label: 'Productos', hint: 'Separados por comas' },
    { name: 'positive_keywords', label: 'Palabras clave positivas', hint: 'Separadas por comas' },
    { name: 'negative_keywords', label: 'Palabras clave negativas', hint: 'Actividades que no realiza' },
    { name: 'cpv_codes', label: 'Códigos CPV', hint: 'Ejemplo: 45000000-7, 72000000-5' }] },
  { title: 'Territorio y capacidad', fields: [
    { name: 'max_travel_km', label: 'Distancia máxima (km)' }, { name: 'budget_min', label: 'Presupuesto mínimo (€)' },
    { name: 'budget_max', label: 'Presupuesto máximo (€)' }, { name: 'certifications', label: 'Certificaciones', hint: 'Separadas por comas' }] },
  { title: 'Preferencias', fields: [
    { name: 'preferred_contract_types', label: 'Tipos de contrato', hint: 'Separados por comas' },
    { name: 'min_days_to_prepare', label: 'Días mínimos para preparar una oferta' },
    { name: 'alert_frequency', label: 'Frecuencia de alertas', hint: 'daily (diaria) o weekly (semanal)' }] },
]
const LIST_FIELDS = ['sectors', 'services', 'products', 'positive_keywords', 'negative_keywords', 'cpv_codes', 'certifications', 'preferred_contract_types']
// Campos numéricos que admiten vacío (se envían como null).
const NULLABLE_NUMBER_FIELDS = ['founded_year', 'employees', 'max_travel_km', 'budget_min', 'budget_max']
// Campos numéricos o cerrados que no admiten vacío (si están vacíos, no se envían).
const REQUIRED_NUMBER_FIELDS = ['min_days_to_prepare', 'alert_frequency']

// Lista del perfil a texto para el formulario.
function asText(v: unknown): string {
  return Array.isArray(v) ? v.join(', ') : String(v ?? '')
}

type Summary = { sectors: string[]; positive_keywords: string[]; cpv_codes: string[]; words: number; summary_text: string; provider?: string }

type AiConfig = {
  provider: string
  base_url: string
  model: string
  has_api_key: boolean
  mcp_url: string
  default_base_urls?: Record<string, string>
  global_provider?: string
  global_configured?: boolean
}

// Configuración de la IA propia de la empresa: OpenAI, Google AI, Anthropic o conexión MCP.
function AiConfigPanel({ companyId }: { companyId: number }) {
  const qc = useQueryClient()
  const [provider, setProvider] = useState('inherit')
  const [baseUrl, setBaseUrl] = useState('')
  const [model, setModel] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [message, setMessage] = useState('')
  const { data } = useQuery({
    queryKey: ['ai-config', companyId],
    queryFn: async () => (await api.get<AiConfig>(`/companies/${companyId}/ai-config/`)).data,
  })
  useEffect(() => {
    if (!data) return
    setProvider(data.provider)
    setBaseUrl(data.base_url)
    setModel(data.model)
  }, [data])
  const save = useMutation({
    mutationFn: async () => (await api.put<AiConfig>(`/companies/${companyId}/ai-config/`, {
      provider, base_url: baseUrl, model, api_key: apiKey,
    })).data,
    onSuccess: (res) => {
      setApiKey('')
      setMessage('Configuración de IA guardada.')
      qc.invalidateQueries({ queryKey: ['ai-config', companyId] })
      if (res.mcp_url) setMessage('Configuración de IA guardada. Endpoint MCP listo.')
    },
    onError: (err) => setMessage(errorMessage(err)),
  })
  if (!data) return null
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="text-lg font-semibold text-slate-900">IA propia (opcional)</h2>
      <p className="mt-1 text-sm text-slate-600">
        Use su propia IA con OpenAI, Google AI (Gemini) o Anthropic, o conecte su asistente por MCP. Si no la configura, se usa la IA de la plataforma o el modo demo.
      </p>
      <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Field label="Proveedor de IA" id="ai-provider">
          <select id="ai-provider" className={inputClass} value={provider} onChange={(e) => setProvider(e.target.value)}>
            <option value="inherit">Usar la IA de la plataforma</option>
            <option value="openai">OpenAI (o API compatible)</option>
            <option value="google">Google AI (Gemini)</option>
            <option value="anthropic">Anthropic (Claude)</option>
            <option value="mcp">Conectar por MCP (mi IA externa)</option>
            <option value="mock">Modo demo (sin IA)</option>
          </select>
        </Field>
        {['openai', 'google', 'anthropic'].includes(provider) && (
          <>
            <Field label="URL base de la API (opcional)" id="ai-base">
              <input id="ai-base" className={inputClass} value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} placeholder={data.default_base_urls?.[provider] ?? ''} />
            </Field>
            <Field label="Modelo" id="ai-model">
              <input id="ai-model" className={inputClass} value={model} onChange={(e) => setModel(e.target.value)} placeholder={provider === 'google' ? 'gemini-3.8-flash' : provider === 'anthropic' ? 'claude-3-5-sonnet-latest' : 'gpt-4o-mini'} />
            </Field>
            <Field label="Clave API" id="ai-key">
              <input id="ai-key" type="password" autoComplete="off" className={inputClass} value={apiKey} onChange={(e) => setApiKey(e.target.value)} placeholder={data.has_api_key ? 'Clave guardada (déjela vacía para conservarla)' : provider === 'google' ? 'AIza...' : provider === 'anthropic' ? 'sk-ant-...' : 'sk-...'} />
            </Field>
          </>
        )}
      </div>
      {provider === 'mcp' && (
        <div className="mt-4 rounded-lg bg-slate-50 p-3 text-sm text-slate-700">
          <p className="font-medium">Endpoint MCP de la plataforma</p>
          <code className="mt-1 block break-all rounded bg-white p-2 text-xs">{data.mcp_url}</code>
          <p className="mt-2 text-xs text-slate-600">
            Conecte su asistente con su token de acceso (cabecera Authorization: Bearer) y la cabecera X-Company-Id: {companyId}. Podrá leer su perfil y las licitaciones recomendadas.
          </p>
        </div>
      )}
      <div className="mt-4 flex flex-wrap items-center gap-3">
        <button type="button" disabled={save.isPending} onClick={() => save.mutate()} className={buttonClass}>
          {save.isPending ? 'Guardando…' : 'Guardar IA'}
        </button>
        {message && <p role="status" className="text-sm text-slate-700">{message}</p>}
      </div>
    </div>
  )
}

export function CompanyProfilePage() {
  const qc = useQueryClient()
  const companyId = useSession((s) => s.companyId)
  const [message, setMessage] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [proposal, setProposal] = useState<Summary | null>(null)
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
  const schema = z.object({ name: z.string().min(2, 'Escriba el nombre'), contact_email: z.string().email('Email no válido').or(z.literal('')) })
  const values = {
    ...Object.fromEntries(PROFILE_GROUPS.flatMap((g) => g.fields).map((f) => [f.name, asText(company?.[f.name])])),
    name: asText(company?.name),
    contact_email: asText(company?.contact_email),
  }
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<Record<string, string>>({
    resolver: zodResolver(schema) as never,
    values,
  })

  const update = useMutation({
    mutationFn: (vals: Record<string, string>) => {
      const payload: Record<string, unknown> = {}
      for (const [k, v] of Object.entries(vals)) {
        if (LIST_FIELDS.includes(k)) {
          payload[k] = v.split(',').map((s) => s.trim()).filter(Boolean)
        } else if (NULLABLE_NUMBER_FIELDS.includes(k)) {
          payload[k] = v.trim() === '' ? null : v.trim()
        } else if (REQUIRED_NUMBER_FIELDS.includes(k)) {
          if (v.trim() !== '') payload[k] = v.trim()
        } else {
          payload[k] = v ?? ''
        }
      }
      return api.patch(`/companies/${companyId}/`, payload)
    },
    onSuccess: () => {
      setMessage('Datos guardados.')
      qc.invalidateQueries({ queryKey: ['company', companyId] })
      qc.invalidateQueries({ queryKey: ['completeness', companyId] })
    },
    onError: (err) => setMessage(errorMessage(err)),
  })

  const upload = useMutation({
    mutationFn: async (f: File) => {
      const body = new FormData()
      body.append('file', f)
      return (await api.post<Summary>(`/companies/${companyId}/profile-summary/`, body)).data
    },
    onSuccess: (data) => {
      setProposal(data)
      setFile(null)
      setMessage('Resumen guardado en el perfil. Recomendaciones actualizadas.')
      qc.invalidateQueries({ queryKey: ['company', companyId] })
      qc.invalidateQueries({ queryKey: ['completeness', companyId] })
      qc.invalidateQueries({ queryKey: ['recommendations', companyId] })
    },
    onError: (err) => { setProposal(null); setMessage(errorMessage(err)) },
  })

  if (companyId === null) return <p>Seleccione una empresa.</p>
  if (!company) return <p>Cargando…</p>

  const percent = completeness?.percent ?? 0

  return (
    <section className="mx-auto max-w-4xl space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900">Perfil de empresa</h1>
          <p className="mt-1 text-sm text-slate-500">Estos datos guían el radar. Cuanto más completos, mejores resultados.</p>
        </div>
        <div className="w-48">
          <div className="mb-1 flex justify-between text-xs font-medium text-slate-600"><span>Completado</span><span>{percent}%</span></div>
          <div className="h-2.5 overflow-hidden rounded-full bg-slate-200">
            <div className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-teal-600 transition-all duration-700" style={{ width: `${percent}%` }} />
          </div>
        </div>
      </header>

      {completeness && (
        <ul className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          {completeness.items.map((i: { label: string; done: boolean }) => (
            <li key={i.label} className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-sm ${i.done ? 'border-emerald-200 bg-emerald-50 text-emerald-900' : 'border-slate-200 bg-white text-slate-500'}`}>
              <span className={`flex h-5 w-5 items-center justify-center rounded-full text-xs ${i.done ? 'bg-emerald-600 text-white' : 'bg-slate-200'}`}>{i.done ? '✔' : ''}</span>
              {i.label}
            </li>
          ))}
        </ul>
      )}

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-semibold text-slate-900">Subir información de la empresa</h2>
        <p className="mt-1 text-sm text-slate-500">
          Suba un archivo (.md, .txt, .pdf o .docx) con la información de su empresa. La IA lo sintetiza, guarda el contexto en el perfil y actualiza las recomendaciones.
        </p>
        <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-[1fr_auto]">
          <FileDrop
            file={file}
            onChange={setFile}
            accept=".md,.markdown,.txt,.pdf,.docx"
            label="Arrastra el resumen aquí o pulsa para elegirlo"
            hint="PDF, Word, texto o Markdown"
            ariaLabel="Archivo de resumen"
            disabled={upload.isPending}
            compact
          />
          <button type="button" disabled={!file || upload.isPending} onClick={() => file && upload.mutate(file)}
            className={`${buttonClass} self-center whitespace-nowrap`}>
            {upload.isPending ? 'Analizando…' : 'Analizar resumen'}
          </button>
        </div>
        {proposal && (
          <div className="mt-4 animate-[fadeIn_400ms_ease-out] rounded-lg bg-emerald-50 p-4">
            <p className="text-sm font-semibold text-emerald-900">Información guardada en el perfil ({proposal.words} palabras leídas{proposal.provider ? ` · proveedor: ${proposal.provider}` : ''})</p>
            {proposal.summary_text && <p className="mt-2 whitespace-pre-line text-sm text-emerald-900">{proposal.summary_text}</p>}
            <dl className="mt-2 space-y-1 text-sm text-emerald-900">
              <div><dt className="inline font-medium">Sectores: </dt><dd className="inline">{proposal.sectors.join(', ') || 'ninguno'}</dd></div>
              <div><dt className="inline font-medium">Palabras clave: </dt><dd className="inline">{proposal.positive_keywords.join(', ') || 'ninguna'}</dd></div>
              <div><dt className="inline font-medium">CPV: </dt><dd className="inline">{proposal.cpv_codes.join(', ') || 'ninguno'}</dd></div>
            </dl>
            <div className="mt-3 flex gap-2">
              <button type="button" onClick={() => setProposal(null)} className="rounded-md px-3 py-2 text-sm text-slate-600 hover:bg-white">Cerrar</button>
            </div>
          </div>
        )}
      </div>

      <AiConfigPanel companyId={companyId} />

      <form onSubmit={handleSubmit((v) => update.mutate(v as Record<string, string>))} className="space-y-6" noValidate>
        {PROFILE_GROUPS.map((g) => (
          <fieldset key={g.title} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <legend className="px-1 text-base font-semibold text-slate-900">{g.title}</legend>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              {g.fields.map((f) => (
                <Field key={f.name} label={f.label} id={f.name} error={(errors as Record<string, { message?: string } | undefined>)[f.name]?.message}>
                  <input id={f.name} className={inputClass} {...register(f.name)} />
                  {f.hint && <p className="mt-1 text-xs text-slate-500">{f.hint}</p>}
                </Field>
              ))}
            </div>
          </fieldset>
        ))}
        <div className="flex items-center gap-3">
          <button type="submit" disabled={isSubmitting || update.isPending} className={buttonClass}>Guardar cambios</button>
          {message && <p role="status" className="text-sm text-slate-700">{message}</p>}
        </div>
      </form>
    </section>
  )
}
