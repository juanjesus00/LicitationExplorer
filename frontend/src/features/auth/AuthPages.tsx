import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Link, useNavigate } from 'react-router-dom'
import { useState } from 'react'
import { api, errorMessage } from '../../lib/api'
import { useSession } from '../../lib/session'

const loginSchema = z.object({
  email: z.string().email('Email no válido'),
  password: z.string().min(1, 'Escriba la contraseña'),
})

const registerSchema = z.object({
  name: z.string().min(2, 'Escriba su nombre'),
  company_name: z.string().min(2, 'Escriba el nombre de la empresa'),
  email: z.string().email('Email no válido'),
  password: z.string().min(10, 'Mínimo 10 caracteres'),
  accept_terms: z.literal(true, { message: 'Debe aceptar los términos' }),
})

const resetSchema = z.object({ email: z.string().email('Email no válido') })

export function LoginPage() {
  const navigate = useNavigate()
  const setTokens = useSession((s) => s.setTokens)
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
      navigate('/app/dashboard')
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

export function RegisterPage() {
  const navigate = useNavigate()
  const setTokens = useSession((s) => s.setTokens)
  const [error, setError] = useState('')
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm({
    resolver: zodResolver(registerSchema),
  })

  const onSubmit = async (values: z.infer<typeof registerSchema>) => {
    setError('')
    try {
      await api.post('/auth/register/', values)
      const { data } = await api.post('/auth/login/', { username: values.email, password: values.password })
      setTokens(data.access, data.refresh)
      navigate('/app/onboarding')
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  return (
    <AuthCard title="Crear cuenta">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
        <Field label="Nombre" id="name" error={errors.name?.message as string}>
          <input id="name" className={inputClass} {...register('name')} />
        </Field>
        <Field label="Empresa" id="company_name" error={errors.company_name?.message as string}>
          <input id="company_name" className={inputClass} {...register('company_name')} />
        </Field>
        <Field label="Email" id="email" error={errors.email?.message as string}>
          <input id="email" type="email" autoComplete="email" className={inputClass} {...register('email')} />
        </Field>
        <Field label="Contraseña (mínimo 10)" id="password" error={errors.password?.message as string}>
          <input id="password" type="password" autoComplete="new-password" className={inputClass} {...register('password')} />
        </Field>
        <label className="flex items-start gap-2 text-sm">
          <input type="checkbox" className="mt-1" {...register('accept_terms')} />
          <span>Acepto los términos y la política de privacidad.</span>
        </label>
        {errors.accept_terms && <p className="text-sm text-red-700">{errors.accept_terms.message as string}</p>}
        {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
        <button type="submit" disabled={isSubmitting} className={buttonClass}>Crear cuenta</button>
      </form>
    </AuthCard>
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
      <div className="mx-auto max-w-md rounded-xl border border-slate-200 bg-white p-8 shadow-lg">
        <h1 className="mb-6 text-2xl font-semibold text-emerald-900">{title}</h1>
        {children}
      </div>
    </main>
  )
}
