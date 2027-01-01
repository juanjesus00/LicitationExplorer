import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { useState } from 'react'
import { api, errorMessage } from '../../lib/api'
import { useSession, type AccountType } from '../../lib/session'

const loginSchema = z.object({
  email: z.string().email('Email no válido'),
  password: z.string().min(1, 'Escriba la contraseña'),
})

const resetSchema = z.object({ email: z.string().email('Email no válido') })

// Sectores y comunidades para los desplegables del registro.
const SECTORS = ['Limpieza', 'Informática', 'Obras', 'Consultoría', 'Transporte', 'Jardinería', 'Seguridad', 'Suministros', 'Sanidad']
const COMMUNITIES = [
  'Andalucía', 'Aragón', 'Asturias', 'Baleares', 'Canarias', 'Cantabria', 'Castilla-La Mancha',
  'Castilla y León', 'Cataluña', 'Ceuta', 'Comunidad Valenciana', 'Extremadura', 'Galicia',
  'La Rioja', 'Madrid', 'Melilla', 'Murcia', 'Navarra', 'País Vasco',
]

type Company = { id: number; account_type?: AccountType }

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export function LoginPage() {
  const navigate = useNavigate()
  const setTokens = useSession((s) => s.setTokens)
  const setCompany = useSession((s) => s.setCompany)
  const [error, setError] = useState('')
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm({
    resolver: zodResolver(loginSchema),
  })

  const onSubmit = async (values: z.infer<typeof loginSchema>) => {
    setError('')
    try {
      // El backend usa el email como nombre de usuario.
      const { data } = await api.post('/auth/login/', { username: values.email, password: values.password })
      setTokens(data.access, data.refresh)
      // Consulta la empresa para saber si la cuenta es de persona física o de empresa.
      let type: AccountType = 'company'
      try {
        const res = await api.get<{ results?: Company[] } | Company[]>('/companies/')
        const list = Array.isArray(res.data) ? res.data : res.data.results ?? []
        if (list[0]) {
          type = list[0].account_type ?? 'company'
          setCompany(list[0].id, type)
        }
      } catch {
        // Si falla, el selector de empresa lo resolverá.
      }
      navigate(type === 'individual' ? '/app/licitaciones' : '/app/dashboard')
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  return (
    <AuthCard title="Entrar">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
        <Field label="Email" id="email" error={errors.email?.message as string}>
          <input id="email" type="email" autoComplete="email" className={inputClass} {...register('email')} />
        </Field>
        <Field label="Contraseña" id="password" error={errors.password?.message as string}>
          <input id="password" type="password" autoComplete="current-password" className={inputClass} {...register('password')} />
        </Field>
        {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
        <button type="submit" disabled={isSubmitting} className={buttonClass}>Entrar</button>
      </form>
      <div className="mt-4 flex justify-between text-sm">
        <Link to="/registro" className="text-emerald-800 underline">Crear cuenta</Link>
        <Link to="/recuperar-contrasena" className="text-emerald-800 underline">He olvidado la contraseña</Link>
      </div>
    </AuthCard>
  )
}

// ----- Asistente de registro por pasos -----

type WizardData = {
  account_type: AccountType | null
  name: string
  email: string
  password: string
  company_name: string
  sector: string
  community: string
  accept_terms: boolean
}

const INITIAL: WizardData = {
  account_type: null, name: '', email: '', password: '',
  company_name: '', sector: '', community: '', accept_terms: false,
}

const STEP_TITLES = ['Tipo de cuenta', 'Sus datos', 'Su empresa', 'Revisar y crear']

function IconUser() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" className="h-6 w-6" aria-hidden="true">
      <path d="M12 12a4 4 0 1 0 0-8a4 4 0 1 0 0 8M4 21a8 8 0 0 1 16 0" />
    </svg>
  )
}

function IconBuilding() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" className="h-6 w-6" aria-hidden="true">
      <path d="M4 21V5a2 2 0 0 1 2-2h7a2 2 0 0 1 2 2v16M15 9h3a2 2 0 0 1 2 2v10M8 7h3M8 11h3M8 15h3M2 21h20" />
    </svg>
  )
}

export function RegisterPage() {
  const navigate = useNavigate()
  const setTokens = useSession((s) => s.setTokens)
  const setCompany = useSession((s) => s.setCompany)
  const [params] = useSearchParams()
  const initialType = params.get('tipo') === 'individual' ? 'individual' : params.get('tipo') === 'company' ? 'company' : null
  const [data, setData] = useState<WizardData>({ ...INITIAL, account_type: initialType })
  // Pasos: 0 tipo de cuenta, 1 datos personales, 2 empresa (solo empresa), 3 revisar.
  const [step, setStep] = useState(initialType ? 1 : 0)
  const [direction, setDirection] = useState<'next' | 'prev'>('next')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)

  const isCompany = data.account_type === 'company'
  const steps = isCompany || data.account_type === null ? [0, 1, 2, 3] : [0, 1, 3]
  const position = steps.indexOf(step)

  const set = <K extends keyof WizardData>(key: K, value: WizardData[K]) => {
    setData((d) => ({ ...d, [key]: value }))
    setErrors((e) => ({ ...e, [key]: '' }))
  }

  const go = (target: number) => {
    setDirection(target > step ? 'next' : 'prev')
    setStep(target)
  }

  const validate = (current: number): boolean => {
    const e: Record<string, string> = {}
    if (current === 0 && !data.account_type) e.account_type = 'Elija un tipo de cuenta.'
    if (current === 1) {
      if (data.name.trim().length < 2) e.name = 'Escriba su nombre.'
      if (!EMAIL_RE.test(data.email.trim())) e.email = 'Email no válido.'
      if (data.password.length < 10) e.password = 'Mínimo 10 caracteres.'
    }
    if (current === 2 && isCompany) {
      if (data.company_name.trim().length < 2) e.company_name = 'Escriba el nombre de la empresa.'
      if (!data.sector) e.sector = 'Seleccione un sector.'
      if (!data.community) e.community = 'Seleccione una comunidad autónoma.'
    }
    if (current === 3 && !data.accept_terms) e.accept_terms = 'Debe aceptar los términos.'
    setErrors(e)
    return Object.keys(e).length === 0
  }

  const next = () => {
    if (!validate(step)) return
    // Si es persona física, se salta el paso de empresa.
    if (step === 1 && !isCompany) go(3)
    else go(steps[position + 1])
  }

  const prev = () => {
    setErrors({})
    if (step === 3 && !isCompany) go(1)
    else go(steps[position - 1])
  }

  const submit = async () => {
    if (!validate(3) || !data.account_type) return
    setSending(true)
    setError('')
    try {
      const payload = {
        name: data.name.trim(),
        email: data.email.trim(),
        password: data.password,
        account_type: data.account_type,
        accept_terms: true,
        ...(isCompany ? {
          company_name: data.company_name.trim(),
          community: data.community,
          sectors: [data.sector.toLowerCase()],
        } : {}),
      }
      const { data: res } = await api.post('/auth/register/', payload)
      setTokens(res.access, res.refresh)
      setCompany(res.company_id, res.account_type ?? data.account_type)
      navigate(data.account_type === 'individual' ? '/app/licitaciones' : '/app/onboarding')
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setSending(false)
    }
  }

  const progress = ((position + 1) / steps.length) * 100

  return (
    <main className="flex min-h-screen items-center justify-center bg-gradient-to-b from-emerald-50 to-slate-100 px-4 py-10">
      <div className="w-full max-w-xl animate-[popIn_300ms_ease-out]">
        <Link to="/" className="mb-4 inline-flex items-center gap-2 text-lg font-bold tracking-tight text-emerald-800">
          LicitaRadar
        </Link>
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-lg">
          {/* Cabecera con progreso */}
          <div className="border-b border-slate-100 px-6 pb-4 pt-6 sm:px-8">
            <div className="flex items-baseline justify-between gap-3">
              <h1 className="text-2xl font-semibold text-emerald-900">{STEP_TITLES[step]}</h1>
              <span className="text-xs font-medium text-slate-500">Paso {position + 1} de {steps.length}</span>
            </div>
            <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-slate-100" role="progressbar" aria-valuenow={position + 1} aria-valuemin={1} aria-valuemax={steps.length}>
              <div className="h-full rounded-full bg-emerald-700 transition-all duration-500 ease-out" style={{ width: `${progress}%` }} />
            </div>
          </div>

          <form
            className="px-6 py-6 sm:px-8"
            noValidate
            onSubmit={(e) => { e.preventDefault(); if (step === 3) void submit(); else next() }}
          >
            <div
              key={step}
              className={direction === 'next' ? 'animate-[stepInRight_320ms_ease-out]' : 'animate-[stepInLeft_320ms_ease-out]'}
            >
              {step === 0 && (
                <fieldset className="space-y-4" role="radiogroup" aria-label="Tipo de cuenta">
                  <p className="text-sm text-slate-600">¿Cómo va a usar LicitaRadar?</p>
                  <div className="grid gap-3 sm:grid-cols-2">
                    {([
                      { value: 'individual', title: 'Persona física', text: 'Solo licitaciones y acceso directo a cada una.', Icon: IconUser },
                      { value: 'company', title: 'Empresa', text: 'Radar, análisis de pliegos, memoria técnica y documentos.', Icon: IconBuilding },
                    ] as const).map((opt) => {
                      const active = data.account_type === opt.value
                      return (
                        <button
                          type="button"
                          key={opt.value}
                          role="radio"
                          aria-checked={active}
                          onClick={() => set('account_type', opt.value)}
                          className={`relative flex flex-col items-start gap-2 rounded-xl border-2 p-4 text-left transition-all duration-200 ${
                            active
                              ? 'border-emerald-700 bg-emerald-50 shadow-md'
                              : 'border-slate-200 bg-white hover:-translate-y-0.5 hover:border-emerald-300 hover:shadow-sm'
                          }`}
                        >
                          <span className={`flex h-10 w-10 items-center justify-center rounded-lg ${active ? 'bg-emerald-700 text-white' : 'bg-slate-100 text-slate-600'}`}>
                            <opt.Icon />
                          </span>
                          <span className="font-semibold text-slate-900">{opt.title}</span>
                          <span className="text-sm text-slate-600">{opt.text}</span>
                          {active && (
                            <span className="absolute right-3 top-3 flex h-5 w-5 items-center justify-center rounded-full bg-emerald-700 text-xs text-white" aria-hidden="true">✓</span>
                          )}
                        </button>
                      )
                    })}
                  </div>
                  {errors.account_type && <p className="text-sm text-red-700">{errors.account_type}</p>}
                </fieldset>
              )}

              {step === 1 && (
                <div className="space-y-4">
                  <Field label="Nombre y apellidos" id="name" error={errors.name}>
                    <input id="name" autoComplete="name" className={inputClass} value={data.name}
                      onChange={(e) => set('name', e.target.value)} />
                  </Field>
                  <Field label="Email" id="email" error={errors.email}>
                    <input id="email" type="email" autoComplete="email" className={inputClass} value={data.email}
                      onChange={(e) => set('email', e.target.value)} />
                  </Field>
                  <Field label="Contraseña (mínimo 10)" id="password" error={errors.password}>
                    <input id="password" type="password" autoComplete="new-password" className={inputClass} value={data.password}
                      onChange={(e) => set('password', e.target.value)} />
                  </Field>
                </div>
              )}

              {step === 2 && isCompany && (
                <div className="space-y-4">
                  <Field label="Nombre de la empresa" id="company_name" error={errors.company_name}>
                    <input id="company_name" autoComplete="organization" className={inputClass} value={data.company_name}
                      onChange={(e) => set('company_name', e.target.value)} placeholder="Nombre comercial" />
                  </Field>
                  <Field label="Sector principal" id="sector" error={errors.sector}>
                    <select id="sector" className={inputClass} value={data.sector} onChange={(e) => set('sector', e.target.value)}>
                      <option value="">Seleccione un sector</option>
                      {SECTORS.map((s) => <option key={s} value={s}>{s}</option>)}
                    </select>
                  </Field>
                  <Field label="Comunidad autónoma" id="community" error={errors.community}>
                    <select id="community" className={inputClass} value={data.community} onChange={(e) => set('community', e.target.value)}>
                      <option value="">Seleccione una comunidad</option>
                      {COMMUNITIES.map((c) => <option key={c} value={c}>{c}</option>)}
                    </select>
                  </Field>
                  <p className="text-xs text-slate-500">Estos datos se guardan en su perfil. Podrá completarlos más tarde.</p>
                </div>
              )}

              {step === 3 && (
                <div className="space-y-5">
                  <dl className="divide-y divide-slate-100 rounded-lg border border-slate-200 text-sm">
                    <div className="flex justify-between gap-3 px-4 py-2.5">
                      <dt className="text-slate-500">Tipo de cuenta</dt>
                      <dd className="font-medium text-slate-900">{isCompany ? 'Empresa' : 'Persona física'}</dd>
                    </div>
                    <div className="flex justify-between gap-3 px-4 py-2.5">
                      <dt className="text-slate-500">Nombre</dt>
                      <dd className="font-medium text-slate-900">{data.name}</dd>
                    </div>
                    <div className="flex justify-between gap-3 px-4 py-2.5">
                      <dt className="text-slate-500">Email</dt>
                      <dd className="font-medium text-slate-900">{data.email}</dd>
                    </div>
                    {isCompany && (
                      <>
                        <div className="flex justify-between gap-3 px-4 py-2.5">
                          <dt className="text-slate-500">Empresa</dt>
                          <dd className="font-medium text-slate-900">{data.company_name}</dd>
                        </div>
                        <div className="flex justify-between gap-3 px-4 py-2.5">
                          <dt className="text-slate-500">Sector</dt>
                          <dd className="font-medium text-slate-900">{data.sector}</dd>
                        </div>
                        <div className="flex justify-between gap-3 px-4 py-2.5">
                          <dt className="text-slate-500">Comunidad</dt>
                          <dd className="font-medium text-slate-900">{data.community}</dd>
                        </div>
                      </>
                    )}
                  </dl>
                  <label className="flex items-start gap-2 text-sm">
                    <input type="checkbox" className="mt-1" checked={data.accept_terms}
                      onChange={(e) => set('accept_terms', e.target.checked)} />
                    <span>Acepto los términos y la política de privacidad.</span>
                  </label>
                  {errors.accept_terms && <p className="text-sm text-red-700">{errors.accept_terms}</p>}
                  {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
                </div>
              )}
            </div>

            <div className="mt-6 flex gap-3">
              {step > 0 && (
                <button type="button" onClick={prev}
                  className="rounded-md border border-slate-300 bg-white px-4 py-2 font-medium text-slate-700 transition hover:bg-slate-50">
                  Atrás
                </button>
              )}
              {step < 3 ? (
                <button type="submit" className={`${buttonClass} flex-1`}>Continuar</button>
              ) : (
                <button type="submit" disabled={sending} className={`${buttonClass} flex-1`}>
                  {sending ? 'Creando cuenta…' : 'Crear cuenta'}
                </button>
              )}
            </div>
          </form>
        </div>
        <p className="mt-4 text-center text-sm text-slate-600">
          ¿Ya tiene cuenta? <Link to="/login" className="text-emerald-800 underline">Entrar</Link>
        </p>
      </div>
    </main>
  )
}

export function ResetPasswordPage() {
  const [sent, setSent] = useState(false)
  const [error, setError] = useState('')
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm({
    resolver: zodResolver(resetSchema),
  })

  const onSubmit = async (values: z.infer<typeof resetSchema>) => {
    setError('')
    try {
      await api.post('/auth/password-reset/', values)
      setSent(true)
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  return (
    <AuthCard title="Recuperar contraseña">
      {sent ? (
        <p>Si el email existe, le enviaremos un enlace para cambiar la contraseña.</p>
      ) : (
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
          <Field label="Email" id="email" error={errors.email?.message as string}>
            <input id="email" type="email" className={inputClass} {...register('email')} />
          </Field>
          {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
          <button type="submit" disabled={isSubmitting} className={buttonClass}>Enviar enlace</button>
        </form>
      )}
    </AuthCard>
  )
}

export const inputClass = 'w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-900 focus:border-emerald-700 focus:outline-2 focus:outline-emerald-700'
export const buttonClass = 'w-full rounded-md bg-emerald-800 px-4 py-2 font-medium text-white transition hover:bg-emerald-900 disabled:cursor-not-allowed disabled:opacity-50'

export function Field({ label, id, error, children }: {
  label: string; id: string; error?: string; children: React.ReactNode
}) {
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-sm font-medium">{label}</label>
      {children}
      {error && <p className="mt-1 text-sm text-red-700">{error}</p>}
    </div>
  )
}

function AuthCard({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <main className="min-h-screen bg-gradient-to-b from-emerald-50 to-slate-100 px-4 py-12">
      <div className="mx-auto max-w-md animate-[popIn_300ms_ease-out] rounded-xl border border-slate-200 bg-white p-8 shadow-lg">
        <h1 className="mb-6 text-2xl font-semibold text-emerald-900">{title}</h1>
        {children}
      </div>
    </main>
  )
}
