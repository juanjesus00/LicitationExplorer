import axios from 'axios'
import { useSession } from './session'

// Cliente HTTP único. Envía el token y la empresa activa en cada llamada.
export const api = axios.create({ baseURL: '/api/v1' })

api.interceptors.request.use((config) => {
  const { accessToken, companyId } = useSession.getState()
  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`
  if (companyId) config.headers['X-Company-Id'] = String(companyId)
  return config
})

// Si el token de acceso caduca (401), pide uno nuevo con el token de refresco y repite la llamada.
// Si el refresco también falla, cierra la sesión.
let refreshing: Promise<string | null> | null = null

async function refreshAccessToken(): Promise<string | null> {
  const { refreshToken, setTokens, logout } = useSession.getState()
  if (!refreshToken) return null
  try {
    // Se usa axios directo para no entrar en el mismo interceptor.
    const { data } = await axios.post<{ access: string; refresh?: string }>('/api/v1/auth/refresh/', { refresh: refreshToken })
    setTokens(data.access, data.refresh ?? refreshToken)
    return data.access
  } catch {
    logout()
    return null
  }
}

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config as (typeof error.config) & { _retry?: boolean }
    const isRefreshCall = String(original?.url ?? '').includes('auth/refresh')
    if (axios.isAxiosError(error) && error.response?.status === 401 && original && !original._retry && !isRefreshCall) {
      original._retry = true
      refreshing ??= refreshAccessToken().finally(() => { refreshing = null })
      const token = await refreshing
      if (token) {
        original.headers.Authorization = `Bearer ${token}`
        return api(original)
      }
    }
    return Promise.reject(error)
  },
)

// Convierte el error del backend ({ error: { message } }) en texto.
export function errorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as
      | { error?: { message?: string }; detail?: string; [k: string]: unknown }
      | undefined
    if (data?.error?.message) return data.error.message
    if (data?.detail) return String(data.detail)
    // Errores de validación de DRF: { campo: ["mensaje"] }.
    if (data && typeof data === 'object') {
      for (const value of Object.values(data)) {
        if (Array.isArray(value) && typeof value[0] === 'string') return value[0]
        if (typeof value === 'string') return value
      }
    }
    return 'Error de conexión con el servidor.'
  }
  return 'Ha ocurrido un error.'
}
